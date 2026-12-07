"""Management checks MG-1a..MG-5b (RULES.md 5B)."""
from pathlib import Path

from src.data.alpaca import AlpacaClient
from src.data.cache import DiskCache
from src.data.edgar import EdgarClient
from src.management import (assess_management, mg_cash_vs_profit, mg_dividend_policy, mg_impairments,
                            mg_margin_trend, mg_recurring_charges, mg_retained_earnings, mg_roe_vs_peers,
                            mg_share_count, retained_start)
from src.results import CriterionResult, Status
from src.screener import screen_company
from src.sectors import Sector
from tests.conftest import make_company

YEARS = range(2016, 2026)


def _flat(v):
    return {y: v for y in YEARS}


def _history(**over):
    h = dict(net_income=_flat(4e9), equity=_flat(20e9), operating_income=_flat(5e9), revenue=_flat(20e9),
             cfo=_flat(6e9), capex=_flat(1e9), diluted_shares=_flat(1e9), dividends_paid=_flat(3e9))
    h.update(over)
    return h


def _peer(t, roe):
    return make_company(ticker=t, history={"net_income": _flat(roe * 10e9), "equity": _flat(10e9)})


def test_roe_vs_peers_pass_and_fail(cfg):
    c = make_company(history=_history())  # ROE 20%
    peers = [_peer("P1", 0.10), _peer("P2", 0.12), _peer("P3", 0.15)]
    r = mg_roe_vs_peers(c, peers, cfg)
    assert r.status is Status.PASS and r.value == 1.0 and "10 of 10" in r.note
    better = [_peer("P1", 0.30), _peer("P2", 0.32), _peer("P3", 0.35)]
    assert mg_roe_vs_peers(c, better, cfg).status is Status.FAIL


def test_roe_vs_peers_needs_enough_peers(cfg):
    c = make_company(history=_history())
    assert mg_roe_vs_peers(c, [_peer("P1", 0.1)], cfg).status is Status.INSUFFICIENT_DATA


def test_margin_trend(cfg):
    falling = {y: 5e9 - (y - 2016) * 0.3e9 for y in YEARS}
    assert mg_margin_trend(make_company(history=_history()), Sector.INDUSTRIAL, cfg).status is Status.PASS
    assert mg_margin_trend(make_company(history=_history(operating_income=falling)),
                           Sector.INDUSTRIAL, cfg).status is Status.FAIL
    assert mg_margin_trend(make_company(), Sector.FINANCIAL, cfg).status is Status.NA


def test_share_count_buyback_dilution_and_split_guard(cfg):
    down = {y: 1e9 - (y - 2016) * 1e7 for y in YEARS}
    up = {y: 1e9 + (y - 2016) * 5e7 for y in YEARS}
    split = {**_flat(1e9), 2025: 3e9}
    assert mg_share_count(make_company(history=_history(diluted_shares=down)), cfg).status is Status.PASS
    assert mg_share_count(make_company(history=_history(diluted_shares=up)), cfg).status is Status.FAIL
    assert mg_share_count(make_company(history=_history(diluted_shares=split)), cfg).status is Status.INSUFFICIENT_DATA


def test_impairments_and_charges(cfg):
    c = make_company(history=_history())
    assert mg_impairments(c, cfg).status is Status.PASS
    big = make_company(history=_history(goodwill_impairment={2020: 8e9}))  # 20% of 40B equity
    assert mg_impairments(big, cfg).status is Status.FAIL
    assert mg_recurring_charges(c, cfg).status is Status.PASS
    often = make_company(history=_history(restructuring={y: 1e8 for y in range(2018, 2024)}))
    r = mg_recurring_charges(often, cfg)
    assert r.status is Status.FAIL and "6 of the last 10" in r.note


def test_cash_vs_profit(cfg):
    assert mg_cash_vs_profit(make_company(history=_history()), Sector.INDUSTRIAL, cfg).status is Status.PASS
    weak = make_company(history=_history(cfo=_flat(2e9)))
    assert mg_cash_vs_profit(weak, Sector.INDUSTRIAL, cfg).status is Status.FAIL


def test_dividend_policy_two_thirds_or_growth(cfg):
    growth_pass = {"C14-5": CriterionResult("C14-5", Status.PASS, 1.0, "")}
    growth_fail = {"C14-5": CriterionResult("C14-5", Status.FAIL, 0.0, "")}
    assert mg_dividend_policy(make_company(history=_history()), growth_fail, cfg).status is Status.PASS  # 75%
    low = make_company(history=_history(dividends_paid=_flat(1e9)))  # 25%
    assert mg_dividend_policy(low, growth_fail, cfg).status is Status.FAIL
    r = mg_dividend_policy(low, growth_pass, cfg)
    assert r.status is Status.PASS and "grew earnings per share" in r.note


def test_retained_earnings_test(cfg):
    c = make_company(history=_history(dividends_paid=_flat(2e9)), fy_ends={2020: "2020-12-31"},
                     cover_shares={"2021-02-01": 1e9, "2020-02-01": 1.1e9})
    assert retained_start(c, cfg) == (2020, "2021-02-01", 1e9)
    # kept (4-2)*5 = 10B; market value 24B now vs 10 * 1B = 10B then -> +14B, $1.40 per $1
    r = mg_retained_earnings(c, cfg, ("2021-02-01", 10.0))
    assert r.status is Status.PASS and abs(r.value - 1.4) < 1e-9
    assert mg_retained_earnings(c, cfg, ("2021-02-01", 20.0)).status is Status.FAIL
    assert mg_retained_earnings(c, cfg, None).status is Status.INSUFFICIENT_DATA
    all_paid = make_company(history=_history(dividends_paid=_flat(5e9)), fy_ends={2020: "2020-12-31"},
                            cover_shares={"2021-02-01": 1e9})
    assert mg_retained_earnings(all_paid, cfg, ("2021-02-01", 10.0)).status is Status.NA


def test_assess_management_order_and_manual_items(cfg):
    c = make_company(history=_history())
    row = screen_company(c, [], cfg, 2026)
    out = assess_management(c, [], row.results, row.sector, cfg, None)
    ids = [r.rule_id for r in out]
    assert ids == ["MG-1a", "MG-1b", "MG-1c", "MG-1d", "MG-1e", "MG-2a", "MG-2b", "MG-2c", "MG-2d", "MG-2e",
                   "MG-3a", "MG-3b", "MG-3c", "MG-3d", "MG-4a", "MG-4b", "MG-4c", "MG-5a", "MG-5b"]
    by = {r.rule_id: r for r in out}
    assert by["MG-1a"].status == row.results[4].status  # reuses C14-3
    assert all(by[i].status is Status.MANUAL for i in ("MG-2e", "MG-3d", "MG-4a", "MG-4b", "MG-4c"))
    assert by["MG-5a"].status is Status.INFO and by["MG-5b"].status is Status.INFO
    assert all(r.note for r in out)  # every check has a one-line summary


def _fy(y, val):
    return {"start": f"{y}-01-01", "end": f"{y}-12-31", "val": val, "fy": y, "fp": "FY", "form": "10-K",
            "filed": f"{y + 1}-02-15"}


def test_edgar_history_series(tmp_path):
    gaap = {
        "EarningsPerShareDiluted": {"units": {"USD/shares": [_fy(2024, 1.0), _fy(2025, 2.0)]}},
        "NetIncomeLoss": {"units": {"USD": [_fy(2024, 10.0), _fy(2025, 20.0)]}},
        "ProfitLoss": {"units": {"USD": [_fy(2023, 5.0), _fy(2025, 99.0)]}},
        "WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": [_fy(2025, 7.0)]}},
        "StockholdersEquity": {"units": {"USD": [
            {"end": "2025-12-31", "val": 100.0, "form": "10-K", "filed": "2026-02-15"},
            {"end": "2024-12-31", "val": 90.0, "form": "10-K", "filed": "2025-02-15"}]}},
    }
    dei = {"EntityCommonStockSharesOutstanding": {"units": {"shares": [
        {"end": "2026-02-01", "val": 3.0, "filed": "2026-02-15", "accn": "a"},
        {"end": "2026-02-01", "val": 4.0, "filed": "2026-02-15", "accn": "a"}]}}}
    facts = {"facts": {"us-gaap": gaap, "dei": dei}}
    f = EdgarClient(lambda url, h: facts, DiskCache(tmp_path), "UA", {"ttl_days": 1}).company_fields(9)
    assert f["cik"] == 9
    assert f["history"]["net_income"] == {2023: 5.0, 2024: 10.0, 2025: 20.0}  # first tag wins per year
    assert f["history"]["diluted_shares"] == {2025: 7.0}
    assert f["history"]["equity"] == {2024: 90.0, 2025: 100.0}
    assert f["fy_ends"] == {2024: "2024-12-31", 2025: "2025-12-31"}
    assert f["cover_shares"] == {"2026-02-01": 7.0}


def test_alpaca_past_close_market_data_only_and_cached(tmp_path):
    seen = []

    def fetch(url, headers):
        seen.append(url)
        return {"bars": {"KO": [{"t": "2021-02-01T05:00:00Z", "c": 48.5}]}}

    cfg = {"data": {"alpaca": {"base_url": "https://data.alpaca.markets", "feed": "iex", "batch_size": 2,
                               "history_ttl_days": 30, "history_lookahead_days": 10}}}
    client = AlpacaClient(fetch, DiskCache(Path(tmp_path)), "ID", "SEC", cfg)
    assert client.close_on_or_after("KO", "2021-02-01") == ("2021-02-01", 48.5)
    assert client.close_on_or_after("KO", "2021-02-01") == ("2021-02-01", 48.5)
    assert len(seen) == 1  # second call served from cache
    assert seen[0].startswith("https://data.alpaca.markets/v2/stocks/bars?symbols=KO")
    assert "adjustment=raw" in seen[0] and "end=2021-02-11" in seen[0]
