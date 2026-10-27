import json
from pathlib import Path

import pytest

from src.data.cache import DiskCache
from src.data.edgar import EdgarClient

FIX = Path(__file__).parent / "fixtures"
SERVED = {
    "company_tickers.json": "edgar_tickers_min.json",
    "submissions/CIK0000001234.json": "edgar_submissions_min.json",
    "companyfacts/CIK0000001234.json": "edgar_companyfacts_min.json",
}


@pytest.fixture
def calls():
    return []


@pytest.fixture
def edgar(tmp_path, calls, cfg):
    def fetch(url, headers):
        calls.append((url, headers))
        for suffix, name in SERVED.items():
            if url.endswith(suffix):
                return json.loads((FIX / name).read_text())
        raise AssertionError(f"unexpected url {url}")
    return EdgarClient(fetch, DiskCache(tmp_path), "Test Agent test@example.com", cfg["data"]["edgar"])


def test_edgar_annual_eps_amendment_wins(edgar):
    f = edgar.company_fields(1234)
    assert f["eps_diluted"][2020] == 2.5
    assert 2025 in f["eps_diluted"] and len(f["eps_diluted"]) == 13
    assert f["latest_fiscal_year"] == 2025


def test_edgar_latest_instant_prefers_newest_10q(edgar):
    f = edgar.company_fields(1234)
    assert f["current_assets"] == 32e9
    assert f["current_liabilities"] == 11e9
    assert f["equity"] == 40e9


def test_edgar_shares_sum_classes(edgar):
    assert edgar.company_fields(1234)["shares_outstanding"] == 1e9


def test_edgar_missing_tags_yield_none(edgar):
    f = edgar.company_fields(1234)
    assert f["goodwill"] is None and f["intangibles"] is None
    assert f["lease_liabilities"] is None and f["short_term_borrowings"] is None
    assert f["current_portion_ltd"] is None
    assert f["long_term_debt"] == 5e9


def test_edgar_revenue_and_cont_ops_notes(edgar):
    f = edgar.company_fields(1234)
    assert f["revenue"] == 20e9
    assert set(f["eps_cont_ops_diluted"]) == set(range(2020, 2026))
    assert "EPS fallback used for 2019 (D-7)" in f["notes"]
    assert not any("2021 (D-7)" in n for n in f["notes"])


def test_edgar_eps_ttm_from_quarter(edgar):
    f = edgar.company_fields(1234)
    assert f["eps_ttm"] == pytest.approx(2.2 + 1.5 - 1.1)  # Q2 YTD, not the 3-month 0.8 - 0.55
    assert any("TTM" in n for n in f["notes"])


def test_edgar_sends_user_agent_and_ticker_lookup(edgar, calls):
    assert edgar.cik_for("tst") == 1234
    assert edgar.cik_for("NOPE") is None
    assert edgar.sic_and_name(1234) == (2080, "TEST CO")
    assert calls[0][0] == "https://www.sec.gov/files/company_tickers.json"
    assert all(h == {"User-Agent": "Test Agent test@example.com"} for _, h in calls)
    assert len(calls) == 2  # tickers fetched once (cached), then submissions


# --- inline-facts tests for fallback paths and the staleness guard ---------------
def _fy(y, val):
    return {"start": f"{y}-01-01", "end": f"{y}-12-31", "val": val, "fy": y, "fp": "FY", "form": "10-K", "filed": f"{y+1}-02-15"}


def _inst(end, val, form="10-K", filed=None):
    return {"end": end, "val": val, "form": form, "filed": filed or end}


def _client(tmp_path, gaap, dei=None):
    base = {"EarningsPerShareDiluted": {"units": {"USD/shares": [_fy(2024, 1.0), _fy(2025, 2.0)]}}}
    base.update({k: {"units": {"USD": v}} for k, v in gaap.items()})
    facts = {"facts": {"us-gaap": base, "dei": dei or {}}}
    return EdgarClient(lambda url, h: facts, DiskCache(tmp_path), "UA", {"ttl_days": 1})


def test_ltd_fallback_uses_common_end(tmp_path):
    c = _client(tmp_path, {
        "LongTermDebt": [_inst("2025-12-31", 10.0), _inst("2026-03-31", 12.0, "10-Q")],
        "LongTermDebtCurrent": [_inst("2025-12-31", 3.0)]})
    assert c.company_fields(1)["long_term_debt"] == 7.0  # both at 2025-12-31, not 12 - 3


def test_ltd_fallback_skipped_without_common_end(tmp_path):
    c = _client(tmp_path, {"LongTermDebt": [_inst("2026-03-31", 12.0, "10-Q")],
                           "LongTermDebtCurrent": [_inst("2025-12-31", 3.0)]})
    assert c.company_fields(1)["long_term_debt"] is None


def test_stale_noncurrent_ltd_loses_to_current_total(tmp_path):
    c = _client(tmp_path, {"LongTermDebtNoncurrent": [_inst("2019-12-31", 99.0)],
                           "LongTermDebt": [_inst("2025-12-31", 10.0)],
                           "LongTermDebtCurrent": [_inst("2025-12-31", 4.0)]})
    assert c.company_fields(1)["long_term_debt"] == 6.0


def test_stale_tags_ignored_generally(tmp_path):
    c = _client(tmp_path, {"StockholdersEquity": [_inst("2019-12-31", 5.0)],
                           "Goodwill": [_inst("2019-12-31", 5.0)],
                           "AssetsCurrent": [_inst("2019-12-31", 5.0)]})
    f = c.company_fields(1)
    assert f["equity"] is None and f["goodwill"] is None and f["current_assets"] is None


def test_lease_sum_with_staleness_guard(tmp_path):
    c = _client(tmp_path, {"OperatingLeaseLiabilityNoncurrent": [_inst("2025-12-31", 5.0)],
                           "OperatingLeaseLiabilityCurrent": [_inst("2025-12-31", 1.0)],
                           "FinanceLeaseLiabilityNoncurrent": [_inst("2018-12-31", 100.0)]})
    assert c.company_fields(1)["lease_liabilities"] == 6.0


def test_commercial_paper_fallback(tmp_path):
    c = _client(tmp_path, {"CommercialPaper": [_inst("2025-12-31", 2.0)]})
    assert c.company_fields(1)["short_term_borrowings"] == 2.0


def test_second_choice_revenue_tag(tmp_path):
    c = _client(tmp_path, {"Revenues": [_fy(2020, 1.0)],
                           "RevenueFromContractWithCustomerExcludingAssessedTax": [_fy(2025, 50.0)]})
    assert c.company_fields(1)["revenue"] == 50.0


def test_eps_ttm_without_prior_year_ytd_falls_back_to_fy(tmp_path):
    c = _client(tmp_path, {})
    facts = c._get("u")  # inline facts served by the fake fetch
    facts["facts"]["us-gaap"]["EarningsPerShareDiluted"]["units"]["USD/shares"].append(
        {"start": "2026-01-01", "end": "2026-03-31", "val": 0.7, "fy": 2026, "fp": "Q1",
         "form": "10-Q", "filed": "2026-05-01"})
    f = c.company_fields(1)
    assert f["eps_ttm"] == 2.0
    assert "eps_ttm = FY EPS (no prior-year YTD comparison)" in f["notes"]


def test_eps_prefers_usd_per_share_unit_over_pure(edgar):
    f = edgar.company_fields(1234)
    assert 2005 not in f["eps_diluted"] and len(f["eps_diluted"]) == 13


def test_unit_fallback_merges_all_units_when_expected_absent(tmp_path):
    facts = {"facts": {"us-gaap": {"AssetsCurrent": {"units": {"EUR": [_inst("2025-12-31", 7.0)]}},
             "EarningsPerShareDiluted": {"units": {"USD/shares": [_fy(2025, 2.0)]}}}, "dei": {}}}
    c = EdgarClient(lambda url, h: facts, DiskCache(tmp_path), "UA", {"ttl_days": 1})
    assert c.company_fields(1)["current_assets"] == 7.0


def test_empty_eps_adds_note(tmp_path):
    facts = {"facts": {"us-gaap": {}, "dei": {}}}
    c = EdgarClient(lambda url, h: facts, DiskCache(tmp_path), "UA", {"ttl_days": 1})
    f = c.company_fields(1)
    assert f["eps_diluted"] == {} and "no annual diluted EPS facts found in EDGAR" in f["notes"]


def test_equity_fallback_tag_with_note(tmp_path):
    tag = "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
    f = _client(tmp_path, {tag: [_inst("2025-12-31", 9.0)]}).company_fields(1)
    assert f["equity"] == 9.0
    assert "equity includes noncontrolling interest (fallback tag, D-5)" in f["notes"]


def test_equity_primary_tag_wins_without_note(tmp_path):
    tag = "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
    f = _client(tmp_path, {"StockholdersEquity": [_inst("2025-12-31", 8.0)],
                           tag: [_inst("2025-12-31", 9.0)]}).company_fields(1)
    assert f["equity"] == 8.0 and not any("noncontrolling" in n for n in f["notes"])


def test_52_53_week_year_end_labels_without_collision(tmp_path):
    def p(start, end, val, filed):
        return {"start": start, "end": end, "val": val, "fy": 0, "fp": "FY", "form": "10-K", "filed": filed}
    eps = [p("2010-12-27", "2012-01-01", 1.0, "2012-02-20"), p("2012-01-02", "2012-12-30", 2.0, "2013-02-20")]
    facts = {"facts": {"us-gaap": {"EarningsPerShareDiluted": {"units": {"USD/shares": eps}}}, "dei": {}}}
    c = EdgarClient(lambda url, h: facts, DiskCache(tmp_path), "UA", {"ttl_days": 1})
    assert c.company_fields(1)["eps_diluted"] == {2011: 1.0, 2012: 2.0}


def test_cik_override_skips_fetch(tmp_path):
    def boom(url, h):
        raise AssertionError("fetch must not be called")
    c = EdgarClient(boom, DiskCache(tmp_path), "UA", {"ttl_days": 1, "cik_overrides": {"XOM": 34088}})
    assert c.cik_for("xom") == 34088
