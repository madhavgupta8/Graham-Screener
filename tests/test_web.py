import json
import threading
import time
from datetime import date
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

import pytest

from src.cli import Plan
from src.data.http import DataError
from src.data.models import MarketInputs
from src.dca import build_schedule
from src.market_level import MarketState, assess_market
from src.screener import check_diversification, screen_universe
from src.web import (Job, make_handler, market_json, parse_ticker, plan_json, resolve_static, rule_limit,
                     safe_error, screen_json)
from tests.conftest import make_company


def test_rule_limits_come_from_config(cfg):
    assert rule_limit("C14-6", "industrial", cfg) == {"limit": cfg["ch14"]["max_pe_avg3"], "direction": "max"}
    assert rule_limit("C14-1", "industrial", cfg)["direction"] == "min"
    assert rule_limit("C5-2c", "utility", cfg)["limit"] == cfg["ch5"]["min_equity_to_cap"]["utility"]
    assert rule_limit("C5-2c", "financial", cfg) is None
    assert rule_limit("P-1", "industrial", cfg) is None


def test_screen_json_shape(cfg):
    rows = screen_universe([make_company(ticker="AAA")], cfg, 2026)
    out = screen_json(rows, [check_diversification(1, cfg)], cfg)
    json.dumps(out)  # serializable
    row = out["rows"][0]
    assert row["ticker"] == "AAA" and row["overall"] == str(rows[0].overall)
    c146 = next(r for r in row["results"] if r["rule_id"] == "C14-6")
    assert c146["limit"]["limit"] == cfg["ch14"]["max_pe_avg3"]
    assert row["info"][0]["rule_id"] == "C8-1"
    assert out["portfolio"][0]["rule_id"] == "P-1"


def test_screen_json_includes_management_summaries(cfg):
    from src.management import assess_management
    c = make_company(ticker="AAA", cik=21344)
    row = screen_universe([c], cfg, 2026)[0]
    assert screen_json([row], [], cfg)["rows"][0]["management"] == []  # screen runs have none
    row.cik = c.cik
    row.management = assess_management(c, [], row.results, row.sector, cfg, None)
    out = screen_json([row], [], cfg)["rows"][0]
    json.dumps(out)
    assert out["cik"] == 21344
    assert [m["rule_id"] for m in out["management"]][:2] == ["MG-1a", "MG-1b"]
    assert all(m["summary"] for m in out["management"])


def test_market_and_plan_json(cfg):
    m = MarketInputs(date(2026, 10, 26), 40.0, 0.03, 0.013, 0.06, {"cape": "Shiller, 2026-10"})
    a = assess_market(m, cfg)
    mj = market_json(m, a)
    assert mj["state"] == "HIGH" and mj["inputs"]["cape"] == {"value": 40.0, "source": "Shiller, 2026-10"}
    sched = build_schedule(date(2026, 11, 1), MarketState.HIGH, 0.5, cfg)
    pj = plan_json(Plan(50000, 0.5, 25000, 25000, 1000, date(2027, 1, 1), sched), a)
    assert pj["next_rebalance"] == "2027-01-01" and len(pj["schedule"]) == len(sched)
    json.dumps(pj)


def test_nan_becomes_null(cfg):
    m = MarketInputs(date(2026, 10, 26), float("nan"), None, None, None, {})
    assert market_json(m, assess_market(m, cfg))["inputs"]["cape"]["value"] is None


def test_static_paths_stay_inside_root(tmp_path):
    (tmp_path / "index.html").write_text("hi")
    (tmp_path.parent / "secret.txt").write_text("no")
    assert resolve_static(tmp_path, "/") == (tmp_path / "index.html").resolve()
    assert resolve_static(tmp_path, "/../secret.txt") is None
    assert resolve_static(tmp_path, "/%2e%2e/secret.txt") is None
    assert resolve_static(tmp_path, "/missing.js") is None


def test_safe_error_hides_unexpected_messages():
    assert safe_error(DataError("HTTP 500 for https://x")) == "HTTP 500 for https://x"
    assert "secret" not in safe_error(RuntimeError("secret-value"))


def test_job_records_error_and_keeps_previous_data():
    calls = iter([{"ok": 1}, DataError("HTTP 503 for https://x")])

    def work():
        v = next(calls)
        if isinstance(v, Exception):
            raise v
        return v

    job = Job(work)
    for _ in range(2):
        assert job.start()
        while job.snapshot()["status"] == "running":
            time.sleep(0.01)
    snap = job.snapshot()
    assert snap["status"] == "error" and snap["data"] == {"ok": 1} and "503" in snap["error"]


@pytest.fixture
def server(cfg, tmp_path):
    (tmp_path / "index.html").write_text("<p>ok</p>")
    cfg = {**cfg, "web": {**cfg["web"], "port": 0}}
    started = []
    jobs = {"market": Job(lambda: started.append(1) or {"x": 1}),
            "check": Job(lambda t: started.append(t) or {"ticker": t}, takes_arg=True)}
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cfg, jobs, tmp_path))
    port = srv.server_address[1]
    cfg["web"]["port"] = port
    srv.RequestHandlerClass = make_handler(cfg, jobs, tmp_path)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield port, started
    srv.shutdown()
    srv.server_close()


def _req(port, method, path, headers=None, body=None):
    c = HTTPConnection("127.0.0.1", port, timeout=5)
    c.request(method, path, body=body, headers=headers or {})
    r = c.getresponse()
    return r.status, r.read()


def test_run_requires_custom_header(server):
    port, started = server
    assert _req(port, "POST", "/api/run/market")[0] == 403
    assert _req(port, "POST", "/api/run/market", {"X-Graham-Run": "1"})[0] == 202
    assert _req(port, "POST", "/api/run/nope", {"X-Graham-Run": "1"})[0] == 404


def test_foreign_host_is_refused(server):
    port, _ = server
    assert _req(port, "GET", "/api/state", {"Host": "evil.example:80"})[0] == 403
    status, body = _req(port, "GET", "/")
    assert status == 200 and b"ok" in body


def test_second_launch_opens_browser_instead_of_failing(cfg, tmp_path, monkeypatch):
    import socket

    import yaml

    from src import web as web_mod
    busy = socket.socket()
    busy.bind(("127.0.0.1", 0))
    busy.listen()
    port = busy.getsockname()[1]
    conf = tmp_path / "c.yaml"
    conf.write_text(yaml.safe_dump({**cfg, "web": {**cfg["web"], "port": port}}))
    opened = []
    monkeypatch.setattr(web_mod.webbrowser, "open", opened.append)
    monkeypatch.chdir(tmp_path)
    try:
        web_mod.main(["--config", str(conf), "--open"])
    finally:
        busy.close()
    assert opened == [f"http://127.0.0.1:{port}/"]


def test_parse_ticker(cfg):
    assert parse_ticker(b'{"ticker": " ko "}', cfg) == "KO"
    assert parse_ticker(b'{"ticker": "brk-b"}', cfg) == "BRK-B"
    assert parse_ticker(b'{"ticker": "BRK.B"}', cfg) == "BRK.B"
    for bad in (b'{"ticker": "../etc"}', b'{"ticker": ""}', b'{"ticker": 5}', b"[1]", b"not json",
                b'{"ticker": "TOOLONGTICKER"}'):
        assert parse_ticker(bad, cfg) is None


def test_check_run_passes_ticker(server):
    port, started = server
    h = {"X-Graham-Run": "1", "Content-Type": "application/json"}
    assert _req(port, "POST", "/api/run/check", h, b'{"ticker": "../x"}')[0] == 400
    assert _req(port, "POST", "/api/run/check", h, b'{"ticker": "ko"}')[0] == 202
    for _ in range(100):
        state = json.loads(_req(port, "GET", "/api/state")[1])["check"]
        if state["status"] != "running":
            break
        time.sleep(0.01)
    assert state["data"] == {"ticker": "KO"} and state["arg"] == "KO" and "KO" in started
