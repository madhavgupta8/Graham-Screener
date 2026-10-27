from src.results import Status
from src.screener import (check_diversification, check_portfolio_earnings_yield,
                          screen_company, screen_universe)
from tests.conftest import make_company

RULE_ORDER = ["C14-1", "C14-2a", "C14-2b", "C14-2c", "C14-3", "C14-4", "C14-5", "C14-6", "C14-7",
              "C5-2a", "C5-2b", "C5-2c", "C5-3", "C5-4a", "C5-4b"]


def test_c8_1_is_informational_only(cfg):
    row = screen_company(make_company(goodwill=30e9), [], cfg, 2026)
    assert row.info[0].rule_id == "C8-1" and row.overall is Status.PASS


def test_c8_1_missing_tangible_book(cfg):
    r = screen_company(make_company(goodwill=50e9), [], cfg, 2026).info[0]
    assert r.status is Status.INSUFFICIENT_DATA and "tangible book" in r.note


def test_railroad_note(cfg):
    assert any("p. 362" in n for n in screen_company(make_company(sic=4011), [], cfg, 2026).notes)
    assert not any("p. 362" in n for n in screen_company(make_company(), [], cfg, 2026).notes)


def test_company_notes_carried(cfg):
    assert "eps fallback" in screen_company(make_company(notes=["eps fallback"]), [], cfg, 2026).notes


def test_screen_company_default_passes_in_rule_order(cfg):
    c = make_company()
    peers = [c] + [make_company(ticker=t, revenue=r) for t, r in [("B", 5e9), ("C", 1e9)]]
    row = screen_company(c, peers, cfg, 2026)
    assert row.overall is Status.PASS and row.ch5_overall is Status.PASS
    assert [r.rule_id for r in row.results] == RULE_ORDER
    assert row.stability_index == 1.0


def test_screen_universe_peers(cfg):
    cs = [make_company(ticker=t, revenue=r) for t, r in [("A", 9e9), ("B", 5e9), ("C", 1e9)]]
    rows = screen_universe(cs, cfg, 2026)
    assert [r.ticker for r in rows] == ["A", "B", "C"]
    assert rows[0].ch5_overall is Status.PASS and rows[2].ch5_overall is Status.FAIL


def test_p1_diversification(cfg):
    assert check_diversification(25, cfg).status is Status.PASS
    assert check_diversification(12, cfg).status is Status.FAIL
    assert check_diversification(31, cfg).status is Status.FAIL
    assert "25" in check_diversification(25, cfg).note


def test_c14_p1_portfolio_earnings_yield():
    cs = [make_company(price=20.0), make_company(price=40.0)]   # EY 10% and 5% -> mean 7.5%
    assert check_portfolio_earnings_yield(cs, 0.075).status is Status.PASS
    assert check_portfolio_earnings_yield(cs, 0.08).status is Status.FAIL
    assert check_portfolio_earnings_yield(cs, None).status is Status.INSUFFICIENT_DATA
    assert check_portfolio_earnings_yield([], 0.05).status is Status.INSUFFICIENT_DATA
