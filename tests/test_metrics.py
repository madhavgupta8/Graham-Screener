from src.metrics import (avg_eps, earnings_yield_avg3, eps_for_growth, eps_growth, market_cap,
                         p_tbv, pb, pe, stability_index, total_debt, working_capital)
from tests.conftest import make_company


def test_avg_eps_requires_every_year():
    assert avg_eps({2023: 1, 2024: 2, 2025: 3}, 2025, 3) == 2
    assert avg_eps({2023: 1, 2025: 3}, 2025, 3) is None


def test_pe_and_pb_none_on_non_positive_denominators():
    assert pe(50, -1.0) is None and pe(50, 0) is None
    assert pb(make_company(equity=-5e9)) is None


def test_pe_and_pb_values():
    assert pe(24.0, 2.0) == 12.0
    assert pe(None, 2.0) is None
    assert round(pb(make_company()), 4) == 0.6


def test_total_debt_includes_d6_components(cfg):
    c = make_company(long_term_debt=5e9, current_portion_ltd=1e9, short_term_borrowings=2e9, lease_liabilities=0.5e9)
    assert total_debt(c, cfg) == 8.5e9


def test_total_debt_respects_config_and_none(cfg):
    c = make_company(current_portion_ltd=1e9, lease_liabilities=0.5e9)
    cfg["debt"]["include_lease_liabilities"] = False
    assert total_debt(c, cfg) == 6e9
    empty = make_company(long_term_debt=None)
    assert total_debt(empty, cfg) is None


def test_eps_growth_uses_cont_ops_with_fallback(cfg):
    eps = {y: 1.0 for y in range(2013, 2026)}; eps.update({2023: 1.5, 2024: 1.5, 2025: 1.5})
    c = make_company(eps_diluted=eps, eps_cont_ops_diluted={2025: 1.8})
    # end avg = (1.5+1.5+1.8)/3 = 1.6 ; base avg 2013-2015 = 1.0
    assert round(eps_growth(c, cfg), 4) == 0.6
    assert eps_for_growth(c)[2025] == 1.8 and eps_for_growth(c)[2024] == 1.5


def test_eps_growth_none_when_base_non_positive(cfg):
    eps = {y: 1.0 for y in range(2013, 2026)}; eps.update({2013: -1, 2014: -1, 2015: 0})
    assert eps_growth(make_company(eps_diluted=eps), cfg) is None


def test_eps_growth_none_when_year_missing_or_no_fiscal_year(cfg):
    assert eps_growth(make_company(eps_diluted={2025: 1.0}), cfg) is None
    assert eps_growth(make_company(latest_fiscal_year=None), cfg) is None


def test_stability_index_ch13_definition():
    eps = {2013: 2, 2014: 2, 2015: 2, 2016: 1.6}   # 20% drop vs prior-3 avg 2.0
    assert stability_index(eps, 2016) == 0.8


def test_stability_index_capped_and_none():
    assert stability_index({2013: 1, 2014: 1, 2015: 1, 2016: 2}, 2016) == 1.0
    assert stability_index({2016: 1}, 2016) is None


def test_market_cap_working_capital_p_tbv_and_yield():
    c = make_company(goodwill=5e9, intangibles=5e9)
    assert market_cap(c) == 24e9
    assert working_capital(c) == 20e9
    assert p_tbv(c) == 24e9 / 30e9
    assert p_tbv(make_company(goodwill=40e9)) is None
    assert market_cap(make_company(price=None)) is None
    assert earnings_yield_avg3(make_company()) == 2.0 / 24.0
    assert earnings_yield_avg3(make_company(price=0)) is None
