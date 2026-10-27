import json
from datetime import date
from pathlib import Path

import pytest

from src.data.alphavantage import AlphaVantageClient
from src.data.alpaca import AlpacaClient
from src.data.cache import DiskCache
from src.data.fred import FredClient
from src.data.shiller import find_xls_url, parse_shiller_rows

FIX = Path(__file__).parent / "fixtures"
cfg_stub = {
    "data": {
        "alphavantage": {"ttl_days": 90, "daily_limit": 25, "dividend_coverage_start": 1999, "min_interval_s": 15},
        "alpaca": {"base_url": "https://data.alpaca.markets", "feed": "iex", "batch_size": 2},
        "fred": {"series_id": "AAA", "ttl_days": 1},
    },
    "market": {"earnings_avg_years": 3},
}


def load(name):
    return json.loads((FIX / name).read_text())


# --- Shiller -----------------------------------------------------------------
HEADER = ["Date", "P", "D", "E", "CPI", "Fraction", "Rate GS10", "Price", "Dividend", "Price", "Earnings",
          "Earnings", "CAPE"]


def test_shiller_decimal_month_october():
    rows = [HEADER,
            [2025.09, 6584.0, 78.48, 235.25] + [""] * 8 + [38.58],
            [2025.1, 6735.7, 78.83, 237.04] + [""] * 8 + [39.21],
            [2025.11, 6740.9, "", ""] + [""] * 8 + [39.15]]
    out = parse_shiller_rows(rows, 1)
    assert out["earnings_month"] == "2025-10" and out["cape_month"] == "2025-11"
    assert out["price_month"] == "2025-11" and out["price"] == 6740.9 and out["cape"] == 39.15
    assert out["dividend_month"] == "2025-10"
    assert out["dividend_yield"] == pytest.approx(78.83 / 6735.7)
    assert out["earnings_yield"] == pytest.approx(237.04 / 6740.9)


def test_shiller_earnings_yield_uses_3y_avg():
    rows = [["junk"], HEADER]
    for i in range(25):  # 25 monthly rows 2023.01 .. 2025.01
        y, m = 2023 + i // 12, i % 12 + 1
        rows.append([y + m / 100, 1000.0 + i, 10.0, 100.0 + i] + [""] * 8 + [30.0])
    out = parse_shiller_rows(rows, 3)
    assert out["earnings_month"] == "2025-01"
    assert out["earnings_yield"] == pytest.approx(((124 + 112 + 100) / 3) / 1024.0)


def test_shiller_short_history_gives_no_earnings_yield():
    rows = [HEADER, [2025.01, 1000.0, 10.0, 100.0] + [""] * 8 + [30.0]]
    assert parse_shiller_rows(rows, 3)["earnings_yield"] is None


@pytest.mark.parametrize("html,expected", [
    ('<a href="https://x.org/files/ie_data.xls">d</a>', "https://x.org/files/ie_data.xls"),
    ('<a href="//img.example.com/ie_data.xls">d</a>', "https://img.example.com/ie_data.xls"),
    ('<a class="a" href="/s/ie_data.xls?v=1">d</a>', "https://shillerdata.com/s/ie_data.xls?v=1"),
])
def test_find_xls_url(html, expected):
    assert find_xls_url('<a href="/other.pdf">x</a>' + html, "https://shillerdata.com/") == expected


# --- Alpha Vantage -----------------------------------------------------------
def test_av_throttle_body_not_cached(tmp_path):
    fetch = lambda url, h: {"Information": "rate limit ... apikey=SECRET"}
    by_year, start, err = AlphaVantageClient(fetch, DiskCache(tmp_path), "SECRET", cfg_stub).dividends_by_year("KO")
    assert by_year == {} and start is None and "SECRET" not in err and err
    assert not any(p.suffix == ".json" and "av_budget" not in p.name for p in tmp_path.rglob("*"))
    assert "SECRET" not in "".join(p.read_text() for p in tmp_path.rglob("*.json"))


def test_av_daily_budget_stops_calls(tmp_path):
    calls = []

    def fetch(url, h):
        calls.append(url)
        return {"Note": "slow down"}

    cfg = {"data": {"alphavantage": {**cfg_stub["data"]["alphavantage"], "daily_limit": 2}}}
    client = AlphaVantageClient(fetch, DiskCache(tmp_path), "K", cfg, sleep=lambda s: None,
                                today=lambda: date(2026, 10, 26))
    client.dividends_by_year("A")
    client.dividends_by_year("B")
    assert len(calls) == 2  # throttled calls still count
    assert client.dividends_by_year("C") == ({}, None, "Alpha Vantage daily limit reached; rerun tomorrow")
    assert len(calls) == 2
    assert json.loads((tmp_path / "av_budget.json").read_text()) == {"2026-10-26": 2}
    # a new day resets the allowance
    client.today = lambda: date(2026, 10, 27)
    client.dividends_by_year("C")
    assert len(calls) == 3


def test_av_spaces_network_calls_but_not_cache_hits(tmp_path):
    sleeps = []
    t = [0.0]
    fake_fetch = lambda url, h: load("av_dividends_min.json")
    client = AlphaVantageClient(fake_fetch, DiskCache(tmp_path), "K", cfg_stub, sleep=sleeps.append,
                                clock=lambda: t[0])
    client.dividends_by_year("KO")
    client.dividends_by_year("PG")  # 2 network calls, no time passes
    assert sleeps == [15]
    client.dividends_by_year("KO")  # cache hit
    assert sleeps == [15]


def test_av_sums_by_ex_date_year(tmp_path):
    urls = []

    def fetch(url, h):
        urls.append(url)
        return load("av_dividends_min.json")

    client = AlphaVantageClient(fetch, DiskCache(tmp_path), "KEY", cfg_stub, sleep=lambda s: None)
    by_year, start, err = client.dividends_by_year("KO")
    assert by_year == {2024: pytest.approx(0.97), 2023: 0.46, 2022: 0.43}
    assert start == 1999 and err is None
    assert urls == ["https://www.alphavantage.co/query?function=DIVIDENDS&symbol=KO&apikey=KEY"]
    assert not any("KEY" in p.name for p in tmp_path.rglob("*"))
    assert client.dividends_by_year("KO")[0] == by_year  # served from cache
    assert len(urls) == 1


def test_av_empty_data_has_no_coverage(tmp_path):
    client = AlphaVantageClient(lambda u, h: {"symbol": "X", "data": []}, DiskCache(tmp_path), "K", cfg_stub,
                                sleep=lambda s: None)
    assert client.dividends_by_year("X") == ({}, None, None)


# --- Alpaca ------------------------------------------------------------------
def test_alpaca_price_fallbacks_and_market_data_only():
    snaps = load("alpaca_snapshots_min.json")
    seen = []

    def fetch(url, headers):
        seen.append((url, headers))
        wanted = url.split("symbols=")[1].split("&")[0].split(",")
        return {s: snaps[s] for s in wanted if s in snaps}

    client = AlpacaClient(fetch, DiskCache(Path("/nonexistent")), "ID", "SEC", cfg_stub)
    prices = client.latest_prices(["AAA", "BBB", "CCC", "ZZZ"])
    assert prices == {"AAA": 101.5, "BBB": 50.25, "CCC": 12.5}
    assert len(seen) == 2  # batch_size 2
    for url, headers in seen:
        assert url.startswith("https://data.alpaca.markets/v2/stocks/snapshots?symbols=")
        assert url.endswith("&feed=iex")
        assert headers == {"APCA-API-KEY-ID": "ID", "APCA-API-SECRET-KEY": "SEC"}
    bad = {"data": {"alpaca": {"base_url": "https://paper-api.alpaca.markets", "feed": "iex", "batch_size": 2}}}
    with pytest.raises(ValueError):
        AlpacaClient(fetch, DiskCache(Path("/nonexistent")), "ID", "SEC", bad)


# --- FRED --------------------------------------------------------------------
def test_fred_skips_dot_and_converts_percent(tmp_path):
    urls = []

    def fetch(url, h):
        urls.append(url)
        return load("fred_aaa_min.json")

    client = FredClient(fetch, DiskCache(tmp_path), "FKEY", cfg_stub)
    value, as_of = client.aaa_yield()
    assert value == pytest.approx(0.0603) and as_of == "2026-09-01"
    assert urls == ["https://api.stlouisfed.org/fred/series/observations?series_id=AAA&api_key=FKEY"
                    "&file_type=json&sort_order=desc&limit=12"]
    assert not any("FKEY" in p.name for p in tmp_path.rglob("*"))


def test_fred_no_usable_observation(tmp_path):
    fetch = lambda u, h: {"observations": [{"date": "2026-10-01", "value": "."}]}
    assert FredClient(fetch, DiskCache(tmp_path), "K", cfg_stub).aaa_yield() == (None, "")


# --- review fixes --------------------------------------------------------------
def test_av_failed_fetch_still_spaces_next_call_and_counts_budget(tmp_path):
    from src.data.http import DataError
    sleeps = []

    def fetch(url, h):
        raise DataError("HTTP 500")

    client = AlphaVantageClient(fetch, DiskCache(tmp_path), "K", cfg_stub, sleep=sleeps.append,
                                clock=lambda: 0.0, today=lambda: date(2026, 10, 26))
    for t in ("A", "B"):
        with pytest.raises(DataError):
            client.dividends_by_year(t)
    assert sleeps == [15]
    assert json.loads((tmp_path / "av_budget.json").read_text()) == {"2026-10-26": 2}


def test_av_malformed_payload_not_cached(tmp_path):
    bad = {"symbol": "KO", "data": [{"ex_dividend_date": "2024-12-13", "amount": "n/a"}]}
    client = AlphaVantageClient(lambda u, h: bad, DiskCache(tmp_path), "K", cfg_stub, sleep=lambda s: None)
    assert client.dividends_by_year("KO") == ({}, None, "Alpha Vantage payload could not be parsed")
    assert not any(p.suffix == ".json" and p.name != "av_budget.json" for p in tmp_path.rglob("*"))


def test_fred_null_value_skipped(tmp_path):
    fetch = lambda u, h: {"observations": [{"date": "2026-10-01", "value": None},
                                           {"date": "2026-09-01", "value": "6.0"}]}
    assert FredClient(fetch, DiskCache(tmp_path), "K", cfg_stub).aaa_yield() == (pytest.approx(0.06), "2026-09-01")


def test_shiller_header_stripped_and_missing_column_error():
    rows = [["Date", "P ", "D", "E", "CAPE"], [2025.1, 10.0, 1.0, 2.0, 30.0]]
    assert parse_shiller_rows(rows, 1)["cape"] == 30.0
    with pytest.raises(ValueError, match="CAPE"):
        parse_shiller_rows([["Date", "P", "D", "E"]], 1)
