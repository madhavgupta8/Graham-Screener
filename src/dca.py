"""Dollar-cost-averaging schedule (RULES.md section 3: DCA-1..DCA-6).

All values come from cfg["dca"].
"""
from dataclasses import dataclass
from datetime import date

from src.market_level import MarketState

DEFERRED_NOTE = "DCA-5 (p. 75): do not start a new plan while market is HIGH; re-run `market`"
SUSPENDED_NOTE = "DCA-4 (p. 75): plan suspended while market is HIGH"
RECHECK_NOTE = "re-check market level each period"


@dataclass(frozen=True)
class DcaRow:
    date: date
    amount: float
    stock_amount: float
    bond_amount: float
    status: str  # "scheduled" | "deferred" | "suspended"
    note: str


def default_start(today: date) -> date:
    """First day of the month after `today` (DCA-1, pp. 29, 118; Q16)."""
    if today.month == 12:
        return date(today.year + 1, 1, 1)
    return date(today.year, today.month + 1, 1)


def build_schedule(start: date, state: MarketState, stock_pct: float, cfg: dict) -> list[DcaRow]:
    """Monthly DCA schedule (DCA-1 pp. 29, 118; DCA-2 p. 118; DCA-3 p. 120;
    DCA-4 p. 75; DCA-5 p. 75; DCA-6 p. 189)."""
    d = cfg["dca"]
    if d["period"] != "monthly":
        raise ValueError(f"unsupported dca.period {d['period']!r}; only 'monthly' is specified (Q16)")
    amount = d["amount"]
    stock_amount = amount * stock_pct
    bond_amount = amount - stock_amount

    if state == MarketState.HIGH and d["plan_is_new"]:
        status, note = "deferred", DEFERRED_NOTE
    elif state == MarketState.HIGH and d["on_high_market"] == "suspend":
        status, note = "suspended", SUSPENDED_NOTE
    else:
        status, note = "scheduled", ""

    rows = []
    for i in range(d["horizon_years"] * 12):
        idx = start.month - 1 + i
        when = date(start.year + idx // 12, idx % 12 + 1, 1)
        row_note = note
        if status == "scheduled" and i == 0:
            row_note = RECHECK_NOTE
        rows.append(DcaRow(when, amount, stock_amount, bond_amount, status, row_note))
    return rows
