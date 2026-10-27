from src.results import Status
from src.screener import (crit_c5_conservative_financing, crit_c5_dividend_record,
                          crit_c5_large, crit_c5_pe_7yr, crit_c5_pe_ttm,
                          crit_c5_prominent)
from src.sectors import Sector
from tests.conftest import make_company

I, U, F = Sector.INDUSTRIAL, Sector.UTILITY, Sector.FINANCIAL


def test_c5_2a_large(cfg):           # $10B
    assert crit_c5_large(make_company(), I, cfg, 2026).status is Status.PASS
    assert crit_c5_large(make_company(price=9.5, shares_outstanding=1e9), I, cfg, 2026).status is Status.NEAR_MISS
    assert crit_c5_large(make_company(price=5.0, shares_outstanding=1e9), I, cfg, 2026).status is Status.FAIL
    assert crit_c5_large(make_company(), F, cfg, 2026).status is Status.NA


def test_c5_2b_prominent_top_third_and_note(cfg):
    peers = [make_company(ticker=t, sic=2080, revenue=r) for t, r in [("A", 90e9), ("B", 50e9), ("C", 10e9), ("D", 5e9), ("E", 1e9), ("F", 0.5e9)]]
    assert crit_c5_prominent(peers[1], peers, cfg).status is Status.PASS     # rank 2/6 = 0.333
    r = crit_c5_prominent(peers[3], peers, cfg)
    assert r.status is Status.FAIL and "p. 123" in r.note


def test_c5_2b_too_few_peers(cfg):
    peers = [make_company(ticker=t, sic=2080, revenue=r) for t, r in [("A", 90e9), ("B", 50e9)]]
    r = crit_c5_prominent(peers[0], peers, cfg)
    assert r.status is Status.INSUFFICIENT_DATA and "p. 123" in r.note


def test_c5_2b_other_industry_excluded_and_self_added(cfg):
    others = [make_company(ticker=t, sic=2080, revenue=r) for t, r in [("A", 90e9), ("B", 50e9)]]
    other_ind = [make_company(ticker="X", sic=3571, revenue=1e12)]
    me = make_company(ticker="ME", sic=2086, revenue=100e9)    # same 2-digit group, not in list
    r = crit_c5_prominent(me, others + other_ind, cfg)
    assert r.status is Status.PASS and r.value == 1 / 3
    assert crit_c5_prominent(make_company(sic=6021), [], cfg).status is Status.NA
    assert crit_c5_prominent(make_company(revenue=None), others, cfg).status is Status.INSUFFICIENT_DATA


def test_c5_2c_industrial_threshold(cfg):
    assert crit_c5_conservative_financing(make_company(), I, cfg, 2026).status is Status.PASS   # 40/45
    assert crit_c5_conservative_financing(make_company(long_term_debt=40e9), I, cfg, 2026).status is Status.PASS   # exactly 50%
    assert crit_c5_conservative_financing(make_company(long_term_debt=60e9), I, cfg, 2026).status is Status.FAIL
    assert crit_c5_conservative_financing(make_company(equity=-1e9), I, cfg, 2026).status is Status.FAIL
    assert crit_c5_conservative_financing(make_company(long_term_debt=None), I, cfg, 2026).status is Status.INSUFFICIENT_DATA
    assert crit_c5_conservative_financing(make_company(), F, cfg, 2026).status is Status.NA


def test_c5_2c_utility_threshold(cfg):
    c = make_company(long_term_debt=80e9)                        # equity share 40/120 = 33%
    assert crit_c5_conservative_financing(c, U, cfg, 2026).status is Status.PASS
    assert crit_c5_conservative_financing(c, I, cfg, 2026).status is Status.FAIL


def test_c5_3_dividend_record(cfg):
    assert crit_c5_dividend_record(make_company(), I, cfg, 2026).status is Status.PASS
    gap = {y: 1.0 for y in range(2000, 2026)}
    for y in (2010, 2011, 2012, 2013, 2014):
        gap[y] = 0.0
    assert crit_c5_dividend_record(make_company(dividends_by_year=gap), I, cfg, 2026).status is Status.FAIL
    assert crit_c5_dividend_record(make_company(dividend_coverage_start=2010), I, cfg, 2026).status is Status.INSUFFICIENT_DATA
    assert crit_c5_dividend_record(make_company(), F, cfg, 2026).status is Status.NA


def test_c5_4a_pe_7yr(cfg):
    assert crit_c5_pe_7yr(make_company(), I, cfg, 2026).status is Status.PASS      # 24 / 2
    assert crit_c5_pe_7yr(make_company(price=60.0), I, cfg, 2026).status is Status.FAIL   # 30x
    assert crit_c5_pe_7yr(make_company(price=26.0 * 2), I, cfg, 2026).status is Status.NEAR_MISS   # 26x
    eps = {y: -1.0 for y in range(2019, 2026)}
    r = crit_c5_pe_7yr(make_company(eps_diluted=eps), I, cfg, 2026)
    assert r.status is Status.FAIL and "≤ 0" in r.note
    assert crit_c5_pe_7yr(make_company(eps_diluted={}), I, cfg, 2026).status is Status.INSUFFICIENT_DATA
    assert crit_c5_pe_7yr(make_company(price=60.0), F, cfg, 2026).status is Status.FAIL    # evaluated for financials


def test_c5_4b_pe_ttm(cfg):
    assert crit_c5_pe_ttm(make_company(), I, cfg, 2026).status is Status.PASS      # 12x
    assert crit_c5_pe_ttm(make_company(price=50.0), I, cfg, 2026).status is Status.FAIL   # 25x
    assert crit_c5_pe_ttm(make_company(eps_ttm=-1.0), I, cfg, 2026).status is Status.FAIL
    assert crit_c5_pe_ttm(make_company(eps_ttm=None), I, cfg, 2026).status is Status.INSUFFICIENT_DATA
    assert crit_c5_pe_ttm(make_company(), F, cfg, 2026).status is Status.PASS


def test_c5_2b_near_miss_band(cfg):
    revs = [(f"P{i}", (20 - i) * 1e9) for i in range(11)]
    peers = [make_company(ticker=t, sic=2080, revenue=r) for t, r in revs]
    r = crit_c5_prominent(peers[3], peers, cfg)          # rank 4 of 11 = 0.3636
    assert r.status is Status.NEAR_MISS and "p. 123" in r.note
    assert crit_c5_prominent(peers[4], peers, cfg).status is Status.FAIL   # 5/11 = 0.4545


def test_c5_price_guard_zero_price(cfg):
    c = make_company(price=0.0)
    for fn in (crit_c5_large, crit_c5_pe_7yr, crit_c5_pe_ttm):
        r = fn(c, I, cfg, 2026)
        assert r.status is Status.INSUFFICIENT_DATA and r.note == "price missing or ≤ 0", fn.__name__
