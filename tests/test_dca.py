import copy
from datetime import date

import pytest

from src.dca import DcaRow, build_schedule, default_start
from src.market_level import MarketState

DEFERRED_NOTE = "DCA-5 (p. 75): do not start a new plan while market is HIGH; re-run `market`"


def _cfg(cfg, **dca):
    c = copy.deepcopy(cfg)
    c["dca"].update(dca)
    return c


def test_schedule_length_and_split(cfg):
    rows = build_schedule(date(2026, 11, 1), MarketState.NORMAL, 0.5, cfg)
    assert len(rows) == 240 and rows[0].stock_amount == 500 and rows[1].date == date(2026, 12, 1)
    assert rows[-1].date == date(2046, 10, 1)
    assert all(r.stock_amount + r.bond_amount == r.amount for r in rows)
    assert all(r.status == "scheduled" for r in rows)
    assert rows[0].note == "re-check market level each period"
    assert all(r.note == "" for r in rows[1:])
    assert isinstance(rows[0], DcaRow)


def test_ignores_start_day(cfg):
    rows = build_schedule(date(2026, 11, 17), MarketState.NORMAL, 0.5, cfg)
    assert rows[0].date == date(2026, 11, 1)


def test_new_plan_deferred_when_high(cfg):
    c = _cfg(cfg, plan_is_new=True)
    rows = build_schedule(date(2026, 11, 1), MarketState.HIGH, 0.5, c)
    assert len(rows) == 240
    assert all(r.status == "deferred" and r.note == DEFERRED_NOTE for r in rows)


def test_existing_plan_continues_when_high(cfg):
    c = _cfg(cfg, plan_is_new=False, on_high_market="continue")
    rows = build_schedule(date(2026, 11, 1), MarketState.HIGH, 0.5, c)
    assert all(r.status == "scheduled" for r in rows)


def test_existing_plan_suspend_option(cfg):
    c = _cfg(cfg, plan_is_new=False, on_high_market="suspend")
    rows = build_schedule(date(2026, 11, 1), MarketState.HIGH, 0.5, c)
    assert all(r.status == "suspended" and "DCA-4 (p. 75)" in r.note for r in rows)
    normal = build_schedule(date(2026, 11, 1), MarketState.NORMAL, 0.5, c)
    assert all(r.status == "scheduled" for r in normal)


def test_non_monthly_period_rejected(cfg):
    with pytest.raises(ValueError):
        build_schedule(date(2026, 11, 1), MarketState.NORMAL, 0.5, _cfg(cfg, period="weekly"))


def test_default_start_rolls_year():
    assert default_start(date(2026, 12, 15)) == date(2027, 1, 1)
    assert default_start(date(2026, 10, 26)) == date(2026, 11, 1)
