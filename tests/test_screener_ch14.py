from src.results import Status
from src.screener import (crit_current_ratio, crit_debt_vs_working_capital,
                          crit_dividend_record, crit_earnings_growth,
                          crit_earnings_stability, crit_pe_3yr, crit_price_to_book,
                          crit_size, crit_utility_debt_to_equity)
from src.sectors import Sector
from tests.conftest import make_company


def test_c14_1_size(cfg):            # $2B (Zweig p.369)
    assert crit_size(make_company(price=1.9, shares_outstanding=1e9), Sector.INDUSTRIAL, cfg, 2026).status is Status.NEAR_MISS
    assert crit_size(make_company(price=1.0, shares_outstanding=1e9), Sector.INDUSTRIAL, cfg, 2026).status is Status.FAIL
    assert crit_size(make_company(), Sector.INDUSTRIAL, cfg, 2026).status is Status.PASS


def test_c14_2a_current_ratio_and_utility_na(cfg):
    assert crit_current_ratio(make_company(current_assets=19e9, current_liabilities=10e9), Sector.INDUSTRIAL, cfg, 2026).status is Status.NEAR_MISS
    assert crit_current_ratio(make_company(), Sector.UTILITY, cfg, 2026).status is Status.NA


def test_c14_2b_debt_vs_working_capital(cfg):
    assert crit_debt_vs_working_capital(make_company(long_term_debt=25e9), Sector.INDUSTRIAL, cfg, 2026).status is Status.FAIL
    assert crit_debt_vs_working_capital(make_company(), Sector.INDUSTRIAL, cfg, 2026).status is Status.PASS
    r = crit_debt_vs_working_capital(make_company(current_assets=5e9), Sector.INDUSTRIAL, cfg, 2026)
    assert r.status is Status.FAIL and "working capital" in r.note
    assert crit_debt_vs_working_capital(make_company(), Sector.UTILITY, cfg, 2026).status is Status.NA


def test_c14_2c_utility_debt_to_equity(cfg):
    assert crit_utility_debt_to_equity(make_company(long_term_debt=70e9, equity=40e9), Sector.UTILITY, cfg, 2026).status is Status.PASS
    assert crit_utility_debt_to_equity(make_company(long_term_debt=100e9, equity=40e9), Sector.UTILITY, cfg, 2026).status is Status.FAIL
    assert crit_utility_debt_to_equity(make_company(equity=-1e9), Sector.UTILITY, cfg, 2026).status is Status.FAIL
    assert crit_utility_debt_to_equity(make_company(), Sector.INDUSTRIAL, cfg, 2026).status is Status.NA


def _eps(**over):
    eps = {y: 2.0 for y in range(2016, 2026)}
    eps.update(over)
    return eps


def test_c14_3_one_deficit_year_is_near_miss_two_fail(cfg):
    assert crit_earnings_stability(make_company(), Sector.INDUSTRIAL, cfg, 2026).status is Status.PASS
    one = make_company(eps_diluted=_eps(**{}) | {2020: -1.0})
    assert crit_earnings_stability(one, Sector.INDUSTRIAL, cfg, 2026).status is Status.NEAR_MISS
    two = make_company(eps_diluted=_eps() | {2020: -1.0, 2021: 0.0})
    assert crit_earnings_stability(two, Sector.INDUSTRIAL, cfg, 2026).status is Status.FAIL


def test_c14_3_short_history_insufficient(cfg):          # 6 FYs of EPS only (recent IPO)
    c = make_company(eps_diluted={y: 2.0 for y in range(2020, 2026)})
    r = crit_earnings_stability(c, Sector.INDUSTRIAL, cfg, 2026)
    assert r.status is Status.INSUFFICIENT_DATA and "6" in r.note
    assert crit_earnings_stability(make_company(latest_fiscal_year=None), Sector.INDUSTRIAL, cfg, 2026).status is Status.INSUFFICIENT_DATA


def test_c14_4_dividends_20y_and_coverage(cfg):          # gap year -> NEAR_MISS; coverage_start=2015 -> INSUFFICIENT_DATA
    assert crit_dividend_record(make_company(), Sector.INDUSTRIAL, cfg, 2026).status is Status.PASS
    gap = {y: 1.0 for y in range(2000, 2026) if y != 2010}
    assert crit_dividend_record(make_company(dividends_by_year=gap), Sector.INDUSTRIAL, cfg, 2026).status is Status.NEAR_MISS
    gaps = {y: 1.0 for y in range(2000, 2026) if y not in (2010, 2011, 2012)}
    assert crit_dividend_record(make_company(dividends_by_year=gaps), Sector.INDUSTRIAL, cfg, 2026).status is Status.FAIL
    r = crit_dividend_record(make_company(dividend_coverage_start=2015), Sector.INDUSTRIAL, cfg, 2026)
    assert r.status is Status.INSUFFICIENT_DATA and "dividend source covers from 2015" in r.note
    assert crit_dividend_record(make_company(dividend_coverage_start=None), Sector.INDUSTRIAL, cfg, 2026).status is Status.INSUFFICIENT_DATA


def _growth_eps(base, end):
    # t=2025: base window 2013-2015, end window 2023-2025
    eps = {y: 1.0 for y in range(2013, 2026)}
    eps.update({y: base for y in (2013, 2014, 2015)})
    eps.update({y: end for y in (2023, 2024, 2025)})
    return eps


def test_c14_5_growth_and_negative_base(cfg):            # 0.3333 PASS; 0.31 NEAR_MISS; base<=0 FAIL
    def run(base, end):
        return crit_earnings_growth(make_company(eps_diluted=_growth_eps(base, end)), Sector.INDUSTRIAL, cfg, 2026)
    assert run(3.0, 4.0).status is Status.PASS
    assert run(100.0, 131.0).status is Status.NEAR_MISS
    assert run(100.0, 120.0).status is Status.FAIL
    r = run(0.0, 4.0)
    assert r.status is Status.FAIL and "base-period average EPS ≤ 0" in r.note
    assert run(-1.0, 4.0).status is Status.FAIL
    short = make_company(eps_diluted={y: 2.0 for y in range(2020, 2026)})
    assert crit_earnings_growth(short, Sector.INDUSTRIAL, cfg, 2026).status is Status.INSUFFICIENT_DATA


def test_c14_6_pe_3yr(cfg):
    c = make_company(price=32.0)       # avg EPS 2.0 -> P/E 16
    assert crit_pe_3yr(c, Sector.INDUSTRIAL, cfg, 2026).status is Status.NEAR_MISS
    assert crit_pe_3yr(make_company(price=30.0), Sector.INDUSTRIAL, cfg, 2026).status is Status.PASS
    assert crit_pe_3yr(make_company(price=40.0), Sector.INDUSTRIAL, cfg, 2026).status is Status.FAIL
    assert crit_pe_3yr(make_company(price=None), Sector.INDUSTRIAL, cfg, 2026).status is Status.INSUFFICIENT_DATA


def test_c14_6_negative_avg_eps_fails(cfg):
    c = make_company(eps_diluted={2023: -1.0, 2024: -1.0, 2025: 0.5})
    r = crit_pe_3yr(c, Sector.INDUSTRIAL, cfg, 2026)
    assert r.status is Status.FAIL and "3-yr avg EPS ≤ 0" in r.note
    c = make_company(eps_diluted={2025: 2.0})
    assert crit_pe_3yr(c, Sector.INDUSTRIAL, cfg, 2026).status is Status.INSUFFICIENT_DATA


def test_c14_7_pb_or_blended(cfg):
    # P/B 2.5 but P/E 9 -> 22.5 passes via blended rule (p.349 example)
    c = make_company(price=18.0, equity=7.2e9)   # mcap 18e9 / equity 7.2e9 = 2.5 ; 18/2.0 = 9
    r = crit_price_to_book(c, Sector.INDUSTRIAL, cfg, 2026)
    assert r.status is Status.PASS and r.note == "P/B=2.50, PExPB=22.5"
    # P/B 1.8 (default equity 40e9 -> price 72 gives 1.8), P/E 36 -> 64.8: FAIL
    r = crit_price_to_book(make_company(price=72.0), Sector.INDUSTRIAL, cfg, 2026)
    assert r.status is Status.FAIL and r.note == "P/B=1.80, PExPB=64.8"
    # P/B 1.6 within 10% of 1.5, blended 1.6*32=51.2 fails -> NEAR_MISS
    assert crit_price_to_book(make_company(price=64.0), Sector.INDUSTRIAL, cfg, 2026).status is Status.NEAR_MISS
    # P/B only when avg EPS <= 0
    neg = make_company(eps_diluted={2023: -1.0, 2024: -1.0, 2025: -1.0})
    r = crit_price_to_book(neg, Sector.INDUSTRIAL, cfg, 2026)
    assert r.status is Status.PASS and r.note == "P/B=0.60, PExPB=n/a"
    assert crit_price_to_book(make_company(equity=-1e9), Sector.INDUSTRIAL, cfg, 2026).status is Status.FAIL


def test_financials_only_price_tests(cfg):
    c = make_company(sic=6021)
    assert crit_current_ratio(c, Sector.FINANCIAL, cfg, 2026).status is Status.NA
    assert crit_pe_3yr(c, Sector.FINANCIAL, cfg, 2026).status is Status.PASS
    assert crit_price_to_book(c, Sector.FINANCIAL, cfg, 2026).status is Status.PASS
    for f in (crit_size, crit_debt_vs_working_capital, crit_utility_debt_to_equity,
              crit_earnings_stability, crit_dividend_record, crit_earnings_growth):
        r = f(c, Sector.FINANCIAL, cfg, 2026)
        assert r.status is Status.NA and r.note == "not specified for financials (p. 361)"


def test_c14_price_guard_zero_price(cfg):
    c = make_company(price=0.0)
    for fn in (crit_size, crit_pe_3yr, crit_price_to_book):
        r = fn(c, Sector.INDUSTRIAL, cfg, 2026)
        assert r.status is Status.INSUFFICIENT_DATA and r.note == "price missing or ≤ 0", fn.__name__
