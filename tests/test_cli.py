import csv
from datetime import date

import pytest

from src.cli import write_dca_csv, write_market_csv, write_plan_csv, write_screen_csv
from src.data.http import DataError
from src.data.loader import build_clients, load_companies, load_market, load_peers
from src.data.models import MarketInputs
from src.dca import build_schedule
from src.market_level import MarketState, assess_market
from src.screener import screen_universe
from tests.conftest import make_company


def test_screen_csv_has_why_columns(tmp_path, cfg):
    rows = screen_universe([make_company(ticker="AAA")], cfg, 2026)
    write_screen_csv(rows, tmp_path / "s.csv")
    header = (tmp_path / "s.csv").read_text().splitlines()[0]
    for col in ["overall", "C14-6_status", "C14-6_value", "C14-6_threshold", "C14-7_note", "C8-1_status"]:
        assert col in header
    cols = header.split(",")
    assert cols[:5] == ["ticker", "name", "sector", "overall", "ch5_overall"]
    assert cols[-2:] == ["stability_index", "notes"]
    row = next(csv.DictReader((tmp_path / "s.csv").open()))
    assert row["C14-6_status"] == rows[0].results[7].status
    assert row["C8-1_status"] == rows[0].info[0].status


def test_missing_env_names_variable_not_value(cfg):
    env = {"SEC_USER_AGENT": "secret-ua-value", "ALPACA_KEY": "secret-key-1", "ALPACA_SECRET": "secret-2",
           "FRED_API_KEY": "secret-fred"}  # ALPHA_VANTAGE_KEY absent
    with pytest.raises(ValueError) as e:
        build_clients(cfg, env)
    assert "ALPHA_VANTAGE_KEY" in str(e.value)
    assert not any(v in str(e.value) for v in env.values())


def test_plan_csv_per_holding_dollars(tmp_path, cfg):
    stock, bond = 50000 * 0.5, 50000 * 0.5
    write_plan_csv(50000, 0.5, stock, bond, stock / 25, date(2027, 1, 1), MarketState.NORMAL, tmp_path / "p.csv")
    rows = {r[0]: r[1] for r in csv.reader((tmp_path / "p.csv").open())}
    assert float(rows["per_holding_dollars"]) == 1000
    assert rows["next_rebalance_date"] == "2027-01-01"


def test_dca_csv_rows_and_header(tmp_path, cfg):
    sched = build_schedule(date(2026, 11, 1), MarketState.NORMAL, 0.5, cfg)
    write_dca_csv(sched, tmp_path / "d.csv")
    lines = (tmp_path / "d.csv").read_text().splitlines()
    assert lines[0] == "date,amount,stock_amount,bond_amount,status,note"
    assert len(lines) == len(sched) + 1


def test_market_csv_has_state_and_flag(tmp_path, cfg):
    m = MarketInputs(date(2026, 10, 26), 40.0, 0.03, 0.013, 0.06, {"cape": "Shiller, 2026-10"})
    a = assess_market(m, cfg)
    assert a.state is MarketState.HIGH and a.flags
    write_market_csv(a, m, tmp_path / "m.csv")
    text = (tmp_path / "m.csv").read_text()
    assert "HIGH" in text and a.flags[0] in text and "Shiller, 2026-10" in text


class FakeEdgar:
    def __init__(self, missing=(), broken=()):
        self.missing, self.broken = set(missing), set(broken)

    def cik_for(self, t):
        return None if t in self.missing else hash(t) % 1000 + 1

    def sic_and_name(self, cik):
        return 2080, f"Co{cik}"

    def company_fields(self, cik):
        if cik in {hash(t) % 1000 + 1 for t in self.broken}:
            raise DataError("HTTP 500 for https://example.test/x")
        return dict(equity=1e9, notes=["edgar note"])


class FakeAv:
    def __init__(self, fail=False):
        self.fail = fail

    def dividends_by_year(self, t):
        if self.fail:
            raise DataError("timeout for https://example.test/av")
        return {2020: 1.0}, 1999, None


class FakeAlpaca:
    def __init__(self):
        self.calls = []

    def latest_prices(self, tickers):
        self.calls.append(list(tickers))
        return {t: 10.0 for t in tickers}


def test_load_companies_ticker_not_found(cfg):
    out = load_companies(["AAA", "ZZZ"], FakeEdgar(missing=["ZZZ"]), FakeAv(), FakeAlpaca(), cfg)
    assert "ticker not found in EDGAR" in out[1].notes
    assert out[0].price == 10.0 and out[0].dividends_by_year == {2020: 1.0}


def test_load_companies_edgar_error_degrades_one_ticker(cfg):
    alp = FakeAlpaca()
    out = load_companies(["AAA", "BBB", "CCC"], FakeEdgar(broken=["BBB"]), FakeAv(), alp, cfg)
    assert any("HTTP 500" in n for n in out[1].notes) and out[1].equity is None
    assert out[0].equity == 1e9 and out[2].equity == 1e9
    assert len(alp.calls) == 1 and set(alp.calls[0]) == {"AAA", "CCC"}


def test_load_companies_av_error_keeps_edgar_and_price(cfg):
    out = load_companies(["AAA"], FakeEdgar(), FakeAv(fail=True), FakeAlpaca(), cfg)
    c = out[0]
    assert c.equity == 1e9 and c.price == 10.0
    assert c.dividends_by_year == {} and c.dividend_coverage_start is None
    assert any(n.startswith("dividends unavailable:") for n in c.notes)


class FakeFred:
    def aaa_yield(self):
        return 0.06, "2026-09-01"


def test_load_market_shiller_value_error(cfg):
    def boom():
        raise ValueError("ie_data.xls link not found on Shiller page")
    m = load_market(boom, FakeFred(), cfg, date(2026, 10, 26))
    assert m.cape is None and "Shiller unavailable" in m.sources["cape"]
    assert m.aaa_yield == 0.06
    assert assess_market(m, cfg).state is MarketState.UNKNOWN


def test_load_market_override_aaa(cfg):
    cfg = {**cfg, "market": {**cfg["market"], "overrides": {"aaa_yield": 0.05}}}
    d = dict(cape=30.0, cape_month="2026-10", earnings_yield=0.03, earnings_month="2026-06",
             dividend_yield=0.01, dividend_month="2026-06")
    m = load_market(lambda: d, FakeFred(), cfg, date(2026, 10, 26))
    assert m.aaa_yield == 0.05 and m.sources["aaa_yield"] == "manual override"


def test_load_market_shiller_yield_none_labels_insufficient_history(cfg):
    d = dict(cape=30.0, cape_month="2026-10", earnings_yield=None, earnings_month="2026-06",
             dividend_yield=0.01, dividend_month="2026-06")
    m = load_market(lambda: d, FakeFred(), cfg, date(2026, 10, 26))
    assert m.sp500_earnings_yield is None
    assert m.sources["sp500_earnings_yield"] == "Shiller ie_data.xls, insufficient history"
    assert m.sources["sp500_dividend_yield"] == "Shiller ie_data.xls, 2026-06"


def test_load_peers_uses_edgar_only_and_skips_errors():
    class Edgar(FakeEdgar):
        def company_fields(self, cik):
            out = super().company_fields(cik)
            return {**out, "revenue": 5e9}
    peers = load_peers(["AAA", "ZZZ", "BBB"], Edgar(missing=["ZZZ"], broken=["BBB"]))
    assert [p.ticker for p in peers] == ["AAA"]
    assert peers[0].sic == 2080 and peers[0].revenue == 5e9 and peers[0].price is None


def test_run_check_ranks_against_universe_peers(cfg, tmp_path, monkeypatch):
    from types import SimpleNamespace

    from src import cli
    uni = tmp_path / "u.txt"
    uni.write_text("AAA\nBBB\nCCC\n")
    cfg = {**cfg, "screen": {**cfg["screen"], "universe_file": str(uni)}}
    monkeypatch.setattr(cli, "OUT_DIR", tmp_path)

    class Edgar(FakeEdgar):
        def company_fields(self, cik):
            return {"revenue": 1e9, "notes": []}
    clients = SimpleNamespace(edgar=Edgar(), av=FakeAv(), alpaca=FakeAlpaca(), fred=FakeFred())
    row = cli.run_check(cfg, clients, " bbb ", date(2026, 11, 1))
    assert row.ticker == "BBB"
    assert [r.rule_id for r in row.info] == ["C8-1", "C14-7G", "C14-P1s", "C15-1"]
    rank = next(r for r in row.results if r.rule_id == "C5-2b")
    assert "of 3" in rank.note  # BBB + the two other universe tickers, not BBB twice
    assert {r.rule_id for r in row.results} >= {"C14-1", "C14-7", "C5-2a", "C5-4b"}
    assert (tmp_path / "check_BBB_2026-11-01.csv").exists()
    with pytest.raises(ValueError):
        cli.run_check(cfg, clients, "../etc", date(2026, 11, 1))
