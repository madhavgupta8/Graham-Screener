import csv
from datetime import date

import pytest

from src.cli import write_dca_csv, write_market_csv, write_plan_csv, write_screen_csv
from src.data.loader import build_clients
from src.data.models import MarketInputs
from src.dca import build_schedule
from src.market_level import MarketState, assess_market
from src.screener import screen_universe
from tests.conftest import make_company


def test_screen_csv_has_why_columns(tmp_path, cfg):
    rows = screen_universe([make_company(ticker="AAA")], cfg, 2026)
    write_screen_csv(rows, tmp_path / "s.csv")
    header = (tmp_path / "s.csv").read_text().splitlines()[0]
    for col in ["overall", "C14-6_status", "C14-6_value", "C14-6_threshold", "C14-7_note", "C8-1_status"]:
        assert col in header
    cols = header.split(",")
    assert cols[:5] == ["ticker", "name", "sector", "overall", "ch5_overall"]
    assert cols[-2:] == ["stability_index", "notes"]


def test_missing_env_names_variable_not_value(cfg):
    env = {"SEC_USER_AGENT": "secret-ua-value", "ALPACA_KEY": "secret-key-1", "ALPACA_SECRET": "secret-2",
           "FRED_API_KEY": "secret-fred"}  # ALPHA_VANTAGE_KEY absent
    with pytest.raises(ValueError) as e:
        build_clients(cfg, env)
    assert "ALPHA_VANTAGE_KEY" in str(e.value)
    assert not any(v in str(e.value) for v in env.values())


def test_plan_csv_per_holding_dollars(tmp_path, cfg):
    stock, bond = 50000 * 0.5, 50000 * 0.5
    write_plan_csv(50000, 0.5, stock, bond, stock / 25, date(2027, 1, 1), MarketState.NORMAL, tmp_path / "p.csv")
    rows = {r[0]: r[1] for r in csv.reader((tmp_path / "p.csv").open())}
    assert float(rows["per_holding_dollars"]) == 1000
    assert rows["next_rebalance_date"] == "2027-01-01"


def test_dca_csv_rows_and_header(tmp_path, cfg):
    sched = build_schedule(date(2026, 11, 1), MarketState.NORMAL, 0.5, cfg)
    write_dca_csv(sched, tmp_path / "d.csv")
    lines = (tmp_path / "d.csv").read_text().splitlines()
    assert lines[0] == "date,amount,stock_amount,bond_amount,status,note"
    assert len(lines) == len(sched) + 1


def test_market_csv_has_state_and_flag(tmp_path, cfg):
    m = MarketInputs(date(2026, 10, 26), 40.0, 0.03, 0.013, 0.06, {"cape": "Shiller, 2026-10"})
    a = assess_market(m, cfg)
    assert a.state is MarketState.HIGH and a.flags
    write_market_csv(a, m, tmp_path / "m.csv")
    text = (tmp_path / "m.csv").read_text()
    assert "HIGH" in text and a.flags[0] in text and "Shiller, 2026-10" in text
