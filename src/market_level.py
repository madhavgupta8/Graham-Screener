"""Market level assessment (RULES.md section 4C; M-2, M-3, M-4, M-5, M-12).

All thresholds come from cfg["market"].
"""
from dataclasses import dataclass, replace
from enum import StrEnum

from src.data.models import MarketInputs

_OVERRIDABLE = ("cape", "sp500_earnings_yield", "sp500_dividend_yield", "aaa_yield")


class MarketState(StrEnum):
    HIGH = "HIGH"
    NORMAL = "NORMAL"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class MarketAssessment:
    state: MarketState
    reasons: list[str]
    info: dict[str, float | bool | None]
    flags: list[str]


def apply_overrides(m: MarketInputs, cfg: dict) -> MarketInputs:
    """Replace inputs with non-null market.overrides values (manual inputs, RULES 4C).

    Records "manual override" in sources for each replaced field. Returns a new object.
    """
    overrides = cfg["market"].get("overrides") or {}
    changes: dict = {}
    sources = dict(m.sources)
    for key in _OVERRIDABLE:
        if overrides.get(key) is not None:
            changes[key] = overrides[key]
            sources[key] = "manual override"
    return replace(m, **changes, sources=sources)


def _info(m: MarketInputs, cfg: dict) -> dict[str, float | bool | None]:
    """Informational metrics: M-2 ratios (pp. 76-78, Table 3-3), M-3 two-thirds rule
    (p. 91), M-5 ten-year margin (pp. 514-516). None when an input is missing."""
    ey, dy, aaa = m.sp500_earnings_yield, m.sp500_dividend_yield, m.aaa_yield
    has_aaa = aaa is not None and aaa != 0
    ratio = cfg["market"]["div_to_bond_buy_ratio"]
    return {
        "ey_to_bond": ey / aaa if ey is not None and has_aaa else None,
        "div_to_bond": dy / aaa if dy is not None and has_aaa else None,
        "two_thirds_rule_met": dy >= ratio * aaa if dy is not None and aaa is not None else None,
        # M-5 (p. 515): ten-year horizon, part of the metric's definition, not a threshold
        "margin_10y": 10 * (ey - aaa) if ey is not None and aaa is not None else None,
    }


def assess_market(m: MarketInputs, cfg: dict) -> MarketAssessment:
    """Classify the market as HIGH / NORMAL / LOW / UNKNOWN (RULES 4C).

    HIGH = CAPE > cape_high AND EY < Aaa ([Z] pp. 85-86, M-12; [G] pp. 515-516, M-5, p. 350).
    LOW = CAPE < cape_low (M-12, [Z] p. 86). HIGH adds flags from M-4 (p. 75).
    """
    mk = cfg["market"]
    info = _info(m, cfg)
    reasons: list[str] = []
    ey, aaa, cape = m.sp500_earnings_yield, m.aaa_yield, m.cape

    def done(state: MarketState, flags: list[str] | None = None) -> MarketAssessment:
        return MarketAssessment(state, reasons, info, flags or [])

    if cape is None:
        reasons.append("CAPE missing; market level unknown (M-12, p. 86)")
        return done(MarketState.UNKNOWN)

    hi, lo = mk["cape_high"], mk["cape_low"]
    if cape > hi:
        reasons.append(f"CAPE {cape:g} > {hi:g} (M-12, p. 86)")
        need_ey = mk["require_ey_below_bond_for_high"]
        if need_ey and (ey is None or aaa is None):
            reasons.append("HIGH would depend on missing earnings yield / Aaa yield")
            return done(MarketState.UNKNOWN)
        if not need_ey:
            return done(MarketState.HIGH, ["no_margin (M-4)", "no_increase_in_stock_pct (M-4)"])
        if ey < aaa:
            reasons.append(f"EY {ey:.1%} < Aaa {aaa:.2%} (M-5, p. 515)")
            return done(MarketState.HIGH, ["no_margin (M-4)", "no_increase_in_stock_pct (M-4)"])
        reasons.append(f"CAPE high but EY {ey:.1%} >= Aaa {aaa:.2%}: margin exists (M-5, p. 515)")
        return done(MarketState.NORMAL)
    if cape < lo:
        reasons.append(f"CAPE {cape:g} < {lo:g} (M-12, p. 86)")
        return done(MarketState.LOW)
    reasons.append(f"CAPE {cape:g} between {lo:g} and {hi:g} (M-12, p. 86)")
    return done(MarketState.NORMAL)
