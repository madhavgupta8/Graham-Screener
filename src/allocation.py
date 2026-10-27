"""Stock/bond allocation and rebalancing (RULES.md section 2: A-1..A-7).

All thresholds come from cfg["allocation"], cfg["investor"] and cfg["market"].
"""
from dataclasses import dataclass
from datetime import date

from src.market_level import MarketState


def clamp(pct: float, cfg: dict) -> float:
    """Keep the stock share within the allowed range (A-1, p. 89)."""
    a = cfg["allocation"]
    return min(max(pct, a["min_stock"]), a["max_stock"])


def target_stock_pct(state: MarketState, cfg: dict) -> float:
    """Target stock share for a market state (A-2 pp. 89-90, A-4 p. 90, M-4 p. 75, M-6 p. 90, M-11 p. 89)."""
    a, inv, m = cfg["allocation"], cfg["investor"], cfg["market"]
    pct = a["default_stock"]
    if state == MarketState.HIGH:
        if inv["disquieted"]:
            pct = m["disquieted_stock"]
        else:
            pct = min(a["default_stock"], m["high_max_stock"])
    elif state == MarketState.LOW and inv["confident_above_50"]:
        pct = a["max_stock"]
    return clamp(pct, cfg)


def initial_split(size: float, stock_pct: float) -> tuple[float, float]:
    """Split the portfolio into (stock, bond) amounts (A-2, pp. 89-90)."""
    stock = size * stock_pct
    return stock, size - stock


def next_rebalance_date(after: date, cfg: dict) -> date:
    """Next configured rebalance month-day strictly after `after` (A-3, pp. 104-105)."""
    days = []
    for s in cfg["allocation"]["rebalance_dates"]:
        month, day = (int(p) for p in s.split("-"))
        days.append((month, day))
    candidates = [date(y, mo, d) for y in (after.year, after.year + 1) for mo, d in days]
    return min(c for c in candidates if c > after)


@dataclass(frozen=True)
class Rebalance:
    date: date
    stock_value: float
    bond_value: float
    target_pct: float
    current_pct: float
    stock_trade: float  # positive = move bonds -> stocks


def rebalance(as_of: date, stock_value: float, bond_value: float, target_pct: float) -> Rebalance:
    """Trade needed to restore the target split (A-3, pp. 104-105)."""
    total = stock_value + bond_value
    current = stock_value / total if total else 0.0
    return Rebalance(as_of, stock_value, bond_value, target_pct, current,
                     target_pct * total - stock_value)
