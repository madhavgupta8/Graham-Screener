"""Informational rules C8-1 (TBV/share), C14-7G, C14-P1s, C15-1 and the NCAV inputs (D-8)."""
import ast
import math
import re
from pathlib import Path

import pytest

from src.metrics import graham_number, ncav, ncav_per_share, tbv_per_share
from src.results import Status
from src.screener import (info_earnings_yield_vs_bond, info_graham_number, info_ncav,
                          info_near_tangible_book, screen_company)
from src.sectors import Sector
from src.web import rule_limit
from tests.conftest import make_company
from tests.test_edgar import _client, _inst

ROOT = Path(__file__).resolve().parent.parent


# --- metrics -------------------------------------------------------------------
def test_tbv_per_share():
    assert tbv_per_share(make_company(goodwill=30e9)) == pytest.approx(10.0)
    assert tbv_per_share(make_company(shares_outstanding=None)) is None


def test_graham_number_matches_22_5_product(cfg):
    c = make_company()  # 3-yr EPS 2.0, equity 40e9 / 1e9 shares = 40 per share
    gn = graham_number(2.0, c, cfg["ch14"]["max_pe_x_pb"])
    assert gn == pytest.approx(math.sqrt(22.5 * 2.0 * 40.0))
    # At price = GN, P/E x P/B equals the C14-7 limit exactly.
    assert (gn / 2.0) * (gn / 40.0) == pytest.approx(cfg["ch14"]["max_pe_x_pb"])
    assert graham_number(-1.0, c, 22.5) is None
    assert graham_number(2.0, make_company(equity=-1.0), 22.5) is None


def test_ncav_subtracts_all_liabilities_and_preferred():
    c = make_company(current_assets=30e9, total_liabilities=20e9, preferred_stock=1e9)
    assert ncav(c) == pytest.approx(9e9)
    assert ncav_per_share(c) == pytest.approx(9.0)
    assert ncav(make_company(total_liabilities=None, preferred_stock=0.0)) is None
    assert ncav(make_company(total_liabilities=5e9)) is None  # preferred missing: not available (Q24)
    assert ncav(make_company(total_liabilities=5e9, preferred_stock=0.0)) == pytest.approx(25e9)


# --- screener info rows -------------------------------------------------------
def test_c8_1_note_shows_tbv_per_share(cfg):
    r = info_near_tangible_book(make_company(goodwill=30e9), cfg)
    assert "tangible book $10.00/share" in r.note


def test_c14_7g_graham_number(cfg):
    r = info_graham_number(make_company(), cfg)
    assert r.rule_id == "C14-7G" and r.status is Status.PASS
    assert r.value == pytest.approx(24.0 / math.sqrt(1800.0))
    assert "Graham Number $42.43/share" in r.note
    assert info_graham_number(make_company(price=60.0), cfg).status is Status.FAIL
    neg = make_company(eps_diluted={**make_company().eps_diluted, 2025: -10.0})
    assert info_graham_number(neg, cfg).status is Status.FAIL
    assert info_graham_number(make_company(price=None), cfg).status is Status.INSUFFICIENT_DATA


def test_c14_p1s_per_stock_earnings_yield(cfg):
    assert cfg["ch14"]["min_ey_to_aaa"] == 2.0  # Decision Q21: harsher 2x factor
    r = info_earnings_yield_vs_bond(make_company(), cfg, 0.04)  # EY = 2 / 24 = 8.33%
    assert r.status is Status.PASS and r.value == pytest.approx((2.0 / 24.0) / 0.04)
    # 1.39x would pass the 1x rule of p. 350 but fails the 2x rule.
    assert info_earnings_yield_vs_bond(make_company(), cfg, 0.06).status is Status.FAIL
    assert info_earnings_yield_vs_bond(make_company(), cfg, None).status is Status.INSUFFICIENT_DATA


def test_c15_1_ncav(cfg):
    ind = Sector.INDUSTRIAL
    r = info_ncav(make_company(total_liabilities=5e9, preferred_stock=0.0), ind, cfg)  # NCAV 25/share
    assert r.status is Status.PASS and r.value == pytest.approx(24.0 / 25.0)
    na_pref = info_ncav(make_company(total_liabilities=5e9), ind, cfg)
    assert na_pref.status is Status.INSUFFICIENT_DATA and "preferred stock not available" in na_pref.note
    assert info_ncav(make_company(total_liabilities=20e9, preferred_stock=0.0), ind, cfg).status is Status.FAIL
    neg = info_ncav(make_company(total_liabilities=40e9, preferred_stock=0.0), ind, cfg)  # NCAV <= 0
    assert neg.status is Status.FAIL and "NCAV -$10.00/share" in neg.note
    assert info_ncav(make_company(preferred_stock=0.0), ind, cfg).status is Status.INSUFFICIENT_DATA
    assert info_ncav(make_company(), Sector.FINANCIAL, cfg).status is Status.NA


def test_info_rules_never_change_overall(cfg):
    good = screen_company(make_company(price=60.0, total_liabilities=40e9), [], cfg, 2026, 0.20)
    assert [r.rule_id for r in good.info] == ["C8-1", "C14-7G", "C14-P1s", "C15-1"]
    assert all(r.status is not Status.PASS for r in good.info[1:])
    base = screen_company(make_company(price=60.0), [], cfg, 2026)
    assert good.overall is base.overall and good.ch5_overall is base.ch5_overall


def test_web_limits_for_info_rules(cfg):
    assert rule_limit("C14-7G", "industrial", cfg) == {"limit": cfg["ch14"]["max_price_to_graham_number"],
                                                       "direction": "max"}
    assert rule_limit("C14-P1s", "industrial", cfg)["direction"] == "min"
    assert rule_limit("C15-1", "industrial", cfg)["limit"] == cfg["ch15"]["max_price_to_ncav"]


# --- EDGAR inputs for D-8 -----------------------------------------------------
def test_edgar_liabilities_and_preferred(tmp_path):
    f = _client(tmp_path, {"Liabilities": [_inst("2025-12-31", 20.0)],
                           "PreferredStockValue": [_inst("2025-12-31", 1.0)]}).company_fields(1)
    assert f["total_liabilities"] == 20.0 and f["preferred_stock"] == 1.0


def test_edgar_preferred_never_reported_is_zero(tmp_path):
    f = _client(tmp_path, {}).company_fields(1)
    assert f["preferred_stock"] == 0.0 and any("never reported" in n for n in f["notes"])


def test_edgar_preferred_last_reported_zero_is_zero(tmp_path):
    f = _client(tmp_path, {"PreferredStockValue": [_inst("2015-12-31", 0.0)]}).company_fields(1)
    assert f["preferred_stock"] == 0.0 and any("last reported as 0" in n for n in f["notes"])


def test_edgar_preferred_stale_positive_is_not_available(tmp_path):
    f = _client(tmp_path, {"PreferredStockValue": [_inst("2015-12-31", 5.0)]}).company_fields(1)
    assert f["preferred_stock"] is None and any("not available" in n for n in f["notes"])


def test_edgar_liabilities_fallback_with_note(tmp_path):
    nci = "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
    f = _client(tmp_path, {"LiabilitiesAndStockholdersEquity": [_inst("2025-12-31", 50.0)],
                           nci: [_inst("2025-12-31", 30.0)]}).company_fields(1)
    assert f["total_liabilities"] == 20.0
    assert any("total liabilities =" in n for n in f["notes"])


def test_edgar_liabilities_missing(tmp_path):
    assert _client(tmp_path, {}).company_fields(1)["total_liabilities"] is None


# --- CLAUDE.md rule: docstrings cite a rule ID and a page ---------------------
_RULE = re.compile(r"\b[A-Z]+\d*-\w+|Q\d+")
_PAGE = re.compile(r"\bpp?\. \d|\[EXT\]")


@pytest.mark.parametrize("module", ["src/metrics.py", "src/screener.py"])
def test_rule_docstrings_cite_rule_and_page(module):
    tree = ast.parse((ROOT / module).read_text())
    missing = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            doc = ast.get_docstring(node) or ""
            if not (_RULE.search(doc) and _PAGE.search(doc)):
                missing.append(node.name)
    assert missing == []
