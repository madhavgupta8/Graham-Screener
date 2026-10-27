"""Tests for allocation and rebalancing (RULES.md A-1..A-4, M-4, M-6, M-11)."""
import copy
from datetime import date

from src.allocation import (
    clamp,
    initial_split,
    next_rebalance_date,
    rebalance,
    target_stock_pct,
)
from src.market_level import MarketState


def test_target_by_state(cfg):
    assert target_stock_pct(MarketState.NORMAL, cfg) == 0.50
    assert target_stock_pct(MarketState.HIGH, cfg) == 0.50
    assert target_stock_pct(MarketState.LOW, cfg) == 0.50  # not confident


def test_target_unknown_is_default(cfg):
    assert target_stock_pct(MarketState.UNKNOWN, cfg) == 0.50


def test_high_disquieted_25(cfg):
    c = copy.deepcopy(cfg)
    c["investor"]["disquieted"] = True
    assert target_stock_pct(MarketState.HIGH, c) == 0.25


def test_low_confident_75(cfg):
    c = copy.deepcopy(cfg)
    c["investor"]["confident_above_50"] = True
    assert target_stock_pct(MarketState.LOW, c) == 0.75


def test_clamp_bounds(cfg):
    assert clamp(0.9, cfg) == 0.75 and clamp(0.1, cfg) == 0.25


def test_initial_split():
    assert initial_split(50000, 0.5) == (25000, 25000)


def test_next_rebalance_dates(cfg):
    assert next_rebalance_date(date(2026, 10, 26), cfg) == date(2027, 1, 1)
    assert next_rebalance_date(date(2027, 1, 1), cfg) == date(2027, 7, 4)


def test_rebalance_trade():
    r = rebalance(date(2027, 1, 1), 30000, 20000, 0.5)
    assert r.stock_trade == -5000 and r.current_pct == 0.6
