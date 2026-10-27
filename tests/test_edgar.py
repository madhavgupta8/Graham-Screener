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
    assert f["eps_ttm"] == pytest.approx(2.2 + 0.7 - 0.6)
    assert any("TTM" in n for n in f["notes"])


def test_edgar_sends_user_agent_and_ticker_lookup(edgar, calls):
    assert edgar.cik_for("tst") == 1234
    assert edgar.cik_for("NOPE") is None
    assert edgar.sic_and_name(1234) == (2080, "TEST CO")
    assert calls[0][0] == "https://www.sec.gov/files/company_tickers.json"
    assert all(h == {"User-Agent": "Test Agent test@example.com"} for _, h in calls)
    assert len(calls) == 2  # tickers fetched once (cached), then submissions
