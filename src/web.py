"""Local dashboard: a loopback-only JSON API over the market / screen / plan runs, plus the
static page in web/. Not investment advice; no trading (market-data routes only, via src.cli).

Run with: uv run python -m src.web [--config config.yaml]
"""
import argparse
import errno
import json
import math
import mimetypes
import re
import threading
import time
import webbrowser
from datetime import date
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.cli import OUT_DIR, Plan, run_check, run_market, run_plan, run_screen
from src.config import load_config
from src.data.http import DataError
from src.data.loader import build_clients
from src.results import CriterionResult
from src.screener import ScreenRow

# rule -> (config section, key, direction). Values are read from config at request time.
# C5-2c is sector-dependent and handled in rule_limit().
_LIMITS = {
    "C14-1": ("ch14", "min_market_cap", "min"),
    "C14-2a": ("ch14", "min_current_ratio", "min"),
    "C14-2b": ("ch14", "max_debt_to_working_capital", "max"),
    "C14-2c": ("ch14", "max_debt_to_equity_utility", "max"),
    "C14-3": ("ch14", "stability_years", "min"),
    "C14-4": ("ch14", "dividend_years", "min"),
    "C14-5": ("ch14", "min_growth", "min"),
    "C14-6": ("ch14", "max_pe_avg3", "max"),
    "C14-7": ("ch14", "max_pb", "max"),
    "C5-2a": ("ch5", "min_market_cap", "min"),
    "C5-2b": ("ch5", "prominence_quantile", "max"),
    "C5-3": ("ch5", "dividend_years", "min"),
    "C5-4a": ("ch5", "max_pe_avg7", "max"),
    "C5-4b": ("ch5", "max_pe_ttm", "max"),
    "C8-1": ("ch8", "max_p_tbv", "max"),
    "C14-7G": ("ch14", "max_price_to_graham_number", "max"),
    "C14-P1s": ("ch14", "min_ey_to_aaa", "min"),
    "C15-1": ("ch15", "max_price_to_ncav", "max"),
}


def _num(v):
    """JSON-safe number: NaN/inf become null."""
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def rule_limit(rule_id: str, sector: str, cfg: dict) -> dict | None:
    """Numeric limit and direction for a criterion, from config (RULES.md 1A/1B; C5-2c, p. 122
    is per sector). C14-7 (p. 349) reports P/B against max_pb; its P/E x P/B alternative stays in the note.
    """
    if rule_id == "C5-2c":
        by_sector = cfg["ch5"]["min_equity_to_cap"]
        limit = by_sector.get(sector)
        return None if limit is None else {"limit": limit, "direction": "min"}
    spec = _LIMITS.get(rule_id)
    if spec is None:
        return None
    section, key, direction = spec
    return {"limit": cfg[section][key], "direction": direction}


def _criterion(r: CriterionResult, sector: str, cfg: dict) -> dict:
    """One criterion as JSON: status, value, threshold text, note and numeric limit."""
    return {"rule_id": r.rule_id, "status": str(r.status), "value": _num(r.value),
            "threshold": r.threshold, "note": r.note, "limit": rule_limit(r.rule_id, sector, cfg)}


def screen_json(rows: list[ScreenRow], portfolio: list[CriterionResult], cfg: dict) -> dict:
    """Screen results (C14-1..7, C5-2a..4b; info C8-1, C14-7G, C14-P1s, C15-1) and portfolio checks (P-1, C14-P1) as JSON."""
    return {
        "rows": [{
            "ticker": r.ticker, "name": r.name, "sector": str(r.sector),
            "overall": str(r.overall), "ch5_overall": str(r.ch5_overall),
            "results": [_criterion(x, str(r.sector), cfg) for x in r.results],
            "info": [_criterion(x, str(r.sector), cfg) for x in r.info],
            "stability_index": _num(r.stability_index), "notes": list(r.notes),
            "cik": r.cik,
            "management": [{"rule_id": x.rule_id, "status": str(x.status), "value": _num(x.value),
                            "threshold": x.threshold, "summary": x.note} for x in r.management],
        } for r in rows],
        "portfolio": [{"rule_id": p.rule_id, "status": str(p.status), "value": _num(p.value),
                       "threshold": p.threshold, "note": p.note} for p in portfolio],
    }


def market_json(m, a) -> dict:
    """Market inputs with sources, state, reasons, flags and info (RULES 4C; M-2..M-5, M-12)."""
    names = ("cape", "sp500_earnings_yield", "sp500_dividend_yield", "aaa_yield")
    return {
        "as_of": m.as_of.isoformat(),
        "inputs": {n: {"value": _num(getattr(m, n)), "source": m.sources.get(n, "")} for n in names},
        "state": str(a.state), "reasons": list(a.reasons), "flags": list(a.flags),
        "info": {k: _num(v) for k, v in a.info.items()},
    }


def plan_json(p: Plan, a) -> dict:
    """Allocation (A-1..A-3), per-holding dollars (P-1) and the DCA schedule (DCA-1..DCA-5)."""
    return {
        "market_state": str(a.state), "size": p.size, "stock_pct": p.stock_pct,
        "stock_dollars": p.stock_dollars, "bond_dollars": p.bond_dollars,
        "per_holding": p.per_holding, "next_rebalance": p.next_rebalance.isoformat(),
        "schedule": [{"date": r.date.isoformat(), "amount": r.amount, "stock_amount": r.stock_amount,
                      "bond_amount": r.bond_amount, "status": r.status, "note": r.note}
                     for r in p.schedule],
    }


def config_json(cfg: dict) -> dict:
    """Thresholds the page draws: CAPE bands (4C, M-12), allocation range (A-1, A-2),
    holdings range (P-1), near-miss tolerance (Q11) and the DCA settings (DCA-1, DCA-2)."""
    return {
        "market": {k: cfg["market"][k] for k in ("cape_high", "cape_low", "high_max_stock",
                                                 "div_to_bond_buy_ratio")},
        "allocation": {k: cfg["allocation"][k] for k in ("min_stock", "max_stock", "default_stock")},
        "portfolio": dict(cfg["portfolio"]),
        "near_miss_tolerance": cfg["screen"]["near_miss_tolerance"],
        "dca": {k: cfg["dca"][k] for k in ("amount", "period", "horizon_years")},
    }


def safe_error(e: Exception) -> str:
    """Error text for the page. Data-source errors are already redacted (src.data.http) and a
    missing key names the variable only; anything else is reported by type, never by message."""
    if isinstance(e, (DataError, ValueError)):
        return str(e)
    return f"{type(e).__name__} (see the server console)"


class Job:
    """One background run (market, screen, plan or a one-ticker check) and its latest result.
    A job made with takes_arg=True passes the start() argument (the ticker) to its work."""

    def __init__(self, work, takes_arg: bool = False):
        self.work, self.takes_arg = work, takes_arg
        self.lock = threading.Lock()
        self.status, self.data, self.error = "idle", None, None
        self.started = self.finished = None
        self.arg = None

    def start(self, arg=None) -> bool:
        """Start the run unless it is already running. Returns True if started."""
        with self.lock:
            if self.status == "running":
                return False
            self.status, self.error, self.started, self.arg = "running", None, time.time(), arg
        threading.Thread(target=self._run, args=(arg,), daemon=True).start()
        return True

    def _run(self, arg=None) -> None:
        try:
            data = self.work(arg) if self.takes_arg else self.work()
            status, error = "done", None
        except Exception as e:  # report and keep serving
            data, status, error = None, "error", safe_error(e)
            print(f"run failed: {type(e).__name__}")
        with self.lock:
            if data is not None:
                self.data = data
            self.status, self.error, self.finished = status, error, time.time()

    def snapshot(self) -> dict:
        with self.lock:
            return {"status": self.status, "error": self.error, "started": self.started,
                    "finished": self.finished, "data": self.data, "arg": self.arg}


def make_jobs(cfg: dict) -> dict[str, Job]:
    """market -> run_market, screen -> run_screen, plan -> run_plan, check -> run_check (one
    ticker: C14-1..7, C5-2a..4b, C8-1) from src.cli, each JSON-encoded."""
    def market():
        m, a = run_market(cfg, build_clients(cfg), date.today())
        return market_json(m, a)

    def screen():
        rows, portfolio = run_screen(cfg, build_clients(cfg), date.today())
        return screen_json(rows, portfolio, cfg)

    def plan():
        _, a, p = run_plan(cfg, build_clients(cfg), date.today())
        return plan_json(p, a)

    def check(ticker):
        row = run_check(cfg, build_clients(cfg), ticker, date.today())
        return screen_json([row], [], cfg)["rows"][0]

    return {"market": Job(market), "screen": Job(screen), "plan": Job(plan),
            "check": Job(check, takes_arg=True)}


def parse_ticker(raw: bytes, cfg: dict) -> str | None:
    """Ticker from a JSON body {"ticker": "KO"}, upper-cased; None unless it matches
    web.ticker_pattern (config.yaml)."""
    try:
        t = json.loads(raw or b"{}").get("ticker", "")
    except (ValueError, AttributeError):
        return None
    if not isinstance(t, str):
        return None
    t = t.strip().upper()
    return t if re.fullmatch(cfg["web"]["ticker_pattern"], t) else None


def resolve_static(root: Path, url_path: str) -> Path | None:
    """Map a URL path to a file under root; None for anything outside root or missing."""
    rel = url_path.split("?", 1)[0].lstrip("/") or "index.html"
    root = root.resolve()
    target = (root / rel).resolve()
    if root not in target.parents or not target.is_file():
        return None
    return target


RUN_HEADER = "X-Graham-Run"


def make_handler(cfg: dict, jobs: dict[str, Job], static_root: Path):
    port = cfg["web"]["port"]
    allowed_hosts = {f"{h}:{port}" for h in ("127.0.0.1", "localhost", cfg["web"]["host"])}

    class Handler(BaseHTTPRequestHandler):
        def _local(self) -> bool:
            """Loopback Host only (blocks DNS-rebinding pages from reading results)."""
            return self.headers.get("Host", "") in allowed_hosts

        def _json(self, code: int, body) -> None:
            raw = json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if not self._local():
                return self._json(403, {"error": "forbidden host"})
            path = self.path.split("?", 1)[0]
            if path == "/api/state":
                return self._json(200, {k: j.snapshot() for k, j in jobs.items()})
            if path == "/api/config":
                return self._json(200, config_json(cfg))
            if path.startswith("/api/"):
                return self._json(404, {"error": "unknown endpoint"})
            f = resolve_static(static_root, path)
            if f is None:
                return self._json(404, {"error": "not found"})
            raw = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self):
            # The custom header forces a CORS preflight, which this server never approves,
            # so other sites cannot start runs (and spend API quota) from a browser.
            if not self._local() or self.headers.get(RUN_HEADER) != "1":
                return self._json(403, {"error": "forbidden"})
            name = self.path.split("?", 1)[0].removeprefix("/api/run/")
            job = jobs.get(name)
            if job is None:
                return self._json(404, {"error": "unknown run"})
            if job.takes_arg:
                length = self.headers.get("Content-Length", "0")
                length = min(int(length), 1024) if length.isdigit() else 0
                ticker = parse_ticker(self.rfile.read(length), cfg)
                if ticker is None:
                    return self._json(400, {"error": "invalid ticker"})
                started = job.start(ticker)
            else:
                started = job.start()
            return self._json(HTTPStatus.ACCEPTED if started else HTTPStatus.CONFLICT,
                              {"started": started})

        def log_message(self, fmt, *args):
            if "/api/state" not in self.path:
                super().log_message(fmt, *args)

    return Handler


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m src.web", description="Graham Screener local dashboard")
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--open", action="store_true", help="open the dashboard in the default browser")
    args = p.parse_args(argv)
    cfg = load_config(args.config)
    web = cfg["web"]
    url = f"http://{web['host']}:{web['port']}/"
    OUT_DIR.mkdir(exist_ok=True)
    jobs = make_jobs(cfg)
    try:
        server = ThreadingHTTPServer((web["host"], web["port"]),
                                     make_handler(cfg, jobs, Path(web["static_dir"])))
    except OSError as e:
        if e.errno != errno.EADDRINUSE:
            raise
        # Already running (e.g. a second double-click): just show the open dashboard.
        print(f"Port {web['port']} is in use; the dashboard is probably already running at {url}")
        if args.open:
            webbrowser.open(url)
        return
    print(f"Graham Screener dashboard: {url}  (Ctrl+C to stop)")
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
