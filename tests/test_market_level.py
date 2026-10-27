"""Market level tests (RULES.md 4C; M-2, M-3, M-4, M-5, M-12)."""
import copy
from datetime import date

import pytest

from src.data.models import MarketInputs
from src.market_level import MarketState, apply_overrides, assess_market

INFO_KEYS = {"ey_to_bond", "div_to_bond", "two_thirds_rule_met", "margin_10y"}


def mk(cape=25.0, ey=0.05, dy=0.02, aaa=0.06, **kw):
    return MarketInputs(date(2026, 10, 26), cape=cape, sp500_earnings_yield=ey,
                        sp500_dividend_yield=dy, aaa_yield=aaa, **kw)


def test_high_requires_cape_and_ey_below_bond(cfg):
    m = MarketInputs(date(2026, 10, 26), cape=40.7, sp500_earnings_yield=0.038,
                     sp500_dividend_yield=0.011, aaa_yield=0.0603)
    a = assess_market(m, cfg)
    assert a.state is MarketState.HIGH and "no_margin (M-4)" in a.flags
    assert a.flags == ["no_margin (M-4)", "no_increase_in_stock_pct (M-4)"]
    assert any("CAPE 40.7 > 20" in r for r in a.reasons)
    assert any("EY 3.8% < Aaa 6.03%" in r for r in a.reasons)
    assert a.info["margin_10y"] == pytest.approx(10 * (0.038 - 0.0603))


def test_cape_high_but_ey_above_bond_is_normal(cfg):
    a = assess_market(mk(cape=25, ey=0.07, aaa=0.06), cfg)
    assert a.state is MarketState.NORMAL
    assert a.flags == []
    assert any("EY" in r and "Aaa" in r for r in a.reasons)


def test_high_when_ey_not_required(cfg):
    c = copy.deepcopy(cfg)
    c["market"]["require_ey_below_bond_for_high"] = False
    a = assess_market(mk(cape=25, ey=None, aaa=None), c)
    assert a.state is MarketState.HIGH


def test_unknown_when_high_depends_on_missing_yield(cfg):
    for kw in ({"ey": None}, {"aaa": None}):
        a = assess_market(mk(cape=25, **kw), cfg)
        assert a.state is MarketState.UNKNOWN
        assert "HIGH would depend on missing earnings yield / Aaa yield" in a.reasons
        assert a.flags == []
        assert set(a.info) == INFO_KEYS


def test_low_when_cape_below_10(cfg):
    a = assess_market(mk(cape=8.0), cfg)
    assert a.state is MarketState.LOW and a.flags == []


def test_normal_between_thresholds(cfg):
    a = assess_market(mk(cape=15.0), cfg)
    assert a.state is MarketState.NORMAL and a.flags == []


def test_unknown_when_cape_missing(cfg):
    a = assess_market(mk(cape=None, ey=None, dy=None, aaa=None), cfg)
    assert a.state is MarketState.UNKNOWN and a.reasons and a.flags == []
    assert set(a.info) == INFO_KEYS
    assert all(v is None for v in a.info.values())


def test_info_two_thirds_rule(cfg):
    met = assess_market(mk(cape=15, dy=0.045, aaa=0.06), cfg)
    assert met.info["two_thirds_rule_met"] is True
    assert met.info["div_to_bond"] == pytest.approx(0.75)
    not_met = assess_market(mk(cape=15, dy=0.03, aaa=0.06), cfg)
    assert not_met.info["two_thirds_rule_met"] is False
    missing = assess_market(mk(cape=15, dy=None), cfg)
    assert missing.info["two_thirds_rule_met"] is None
    assert missing.info["div_to_bond"] is None


def test_info_ratios(cfg):
    a = assess_market(mk(cape=15, ey=0.09, aaa=0.045), cfg)
    assert a.info["ey_to_bond"] == pytest.approx(2.0)


def test_overrides_replace_inputs(cfg):
    c = copy.deepcopy(cfg)
    c["market"]["overrides"] = {"cape": 12.0, "aaa_yield": 0.05, "sp500_dividend_yield": None}
    m = mk(cape=40.0, dy=0.02, aaa=0.06)
    out = apply_overrides(m, c)
    assert out is not m
    assert out.cape == 12.0 and out.aaa_yield == 0.05
    assert out.sp500_dividend_yield == 0.02
    assert out.sources["cape"] == "manual override"
    assert out.sources["aaa_yield"] == "manual override"
    assert "sp500_dividend_yield" not in out.sources
    assert m.cape == 40.0 and m.sources == {}


def test_no_overrides_returns_equal_inputs(cfg):
    m = mk()
    assert apply_overrides(m, cfg) == m
