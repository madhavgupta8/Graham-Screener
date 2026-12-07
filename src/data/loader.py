"""Wire the data clients together: universe loading, market inputs, client construction."""
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import xlrd
from dotenv import dotenv_values

from src.data.alpaca import AlpacaClient
from src.data.alphavantage import AlphaVantageClient
from src.data.cache import DiskCache
from src.data.edgar import EdgarClient
from src.data.fred import FredClient
from src.data.http import DataError, Fetch, fetch_bytes, fetch_text, make_fetch
from src.data.models import CompanyData, MarketInputs
from src.market_level import apply_overrides

REQUIRED_ENV = ("SEC_USER_AGENT", "ALPACA_KEY", "ALPACA_SECRET", "ALPHA_VANTAGE_KEY", "FRED_API_KEY")


@dataclass
class Clients:
    edgar: EdgarClient
    av: AlphaVantageClient
    alpaca: AlpacaClient
    fred: FredClient
    cache: DiskCache
    fetch_bytes: Callable[[str], bytes]
    fetch_text: Callable[[str], str]


def build_clients(cfg: dict, env: Mapping[str, str] | None = None) -> Clients:
    """Build every client from .env / environment; a missing key raises naming the variable only."""
    if env is None:
        env = {**dotenv_values(".env"), **os.environ}
    for name in REQUIRED_ENV:
        if not env.get(name):
            raise ValueError(f"missing environment variable: {name}")
    cache = DiskCache(Path(cfg["data"]["cache_dir"]))
    edgar_cfg = cfg["data"]["edgar"]
    edgar_fetch: Fetch = make_fetch(min_interval_s=1.0 / edgar_cfg["max_requests_per_sec"])
    other: Fetch = make_fetch()
    return Clients(
        edgar=EdgarClient(edgar_fetch, cache, env["SEC_USER_AGENT"], edgar_cfg),
        av=AlphaVantageClient(other, cache, env["ALPHA_VANTAGE_KEY"], cfg),
        alpaca=AlpacaClient(other, cache, env["ALPACA_KEY"], env["ALPACA_SECRET"], cfg),
        fred=FredClient(other, cache, env["FRED_API_KEY"], cfg),
        cache=cache, fetch_bytes=fetch_bytes, fetch_text=fetch_text,
    )


def load_companies(tickers: list[str], edgar, av, alpaca, cfg: dict) -> list[CompanyData]:
    """CIK -> SIC/name -> fundamentals -> dividends per ticker, then one batched price call (Q4)."""
    companies: list[CompanyData] = []
    for t in tickers:
        try:
            cik = edgar.cik_for(t)
            if cik is None:
                companies.append(CompanyData(ticker=t, notes=["ticker not found in EDGAR"]))
                continue
            sic, name = edgar.sic_and_name(cik)
            fields = edgar.company_fields(cik)
            notes = list(fields.pop("notes", []))
            by_year, start = {}, None
            try:
                by_year, start, err = av.dividends_by_year(t)
                if err:
                    notes.append(err)
            except DataError as e:
                by_year, start = {}, None
                notes.append(f"dividends unavailable: {e}")
            companies.append(CompanyData(ticker=t, name=name, sic=sic, dividends_by_year=by_year,
                                         dividend_coverage_start=start, notes=notes, **fields))
        except DataError as e:
            companies.append(CompanyData(ticker=t, notes=[f"data error: {e}"]))
    found = [c for c in companies if c.sic is not None or c.name]
    try:
        prices = alpaca.latest_prices([c.ticker for c in found]) if found else {}
        price_err = None
    except DataError as e:
        prices, price_err = {}, f"Alpaca error: {e}"
    for c in found:
        p = prices.get(c.ticker)
        if p is None:
            c.notes.append(price_err or "no price from Alpaca")
        else:
            c.price = p
    return companies


def load_peers(tickers: list[str], edgar) -> list[CompanyData]:
    """C5-2b peer group (p. 123; Decision Q4): SIC and revenue from EDGAR only, so checking one
    ticker does not spend Alpha Vantage or Alpaca calls on the rest of the universe. A peer with
    a data error is skipped (it has no revenue to rank). Peers also carry the EDGAR history
    series for MG-1d (ROE vs. peers, RULES 5B)."""
    peers: list[CompanyData] = []
    for t in tickers:
        try:
            cik = edgar.cik_for(t)
            if cik is None:
                continue
            sic, name = edgar.sic_and_name(cik)
            fields = edgar.company_fields(cik)
        except DataError:
            continue
        peers.append(CompanyData(ticker=t, name=name, sic=sic, revenue=fields.get("revenue"),
                                 history=fields.get("history") or {}))
    return peers


def _shiller_src(d: dict, value_key: str, month_key: str, unavailable: str) -> str:
    """Source label for a Shiller input; says so when the series has insufficient history."""
    if not d:
        return unavailable
    if d.get(value_key) is None:
        return "Shiller ie_data.xls, insufficient history"
    return f"Shiller ie_data.xls, {d[month_key]}"


def load_market(shiller_fn: Callable[[], dict], fred, cfg: dict, today: date) -> MarketInputs:
    """Shiller CAPE/yields plus FRED Aaa, then manual overrides; a failing source leaves None (M-1, M-2)."""
    d: dict = {}
    notes: dict[str, str] = {}
    try:
        d = shiller_fn()
    except (DataError, ValueError, xlrd.XLRDError) as e:
        notes["shiller"] = f"Shiller unavailable: {e}"
    aaa, aaa_asof = None, ""
    try:
        aaa, aaa_asof = fred.aaa_yield()
    except DataError as e:
        notes["aaa_yield"] = f"FRED AAA unavailable: {e}"
    unavailable = notes.get("shiller", "Shiller unavailable")
    sources = {
        "cape": f"Shiller ie_data.xls, {d['cape_month']}" if d else unavailable,
        "sp500_earnings_yield": _shiller_src(d, "earnings_yield", "earnings_month", unavailable),
        "sp500_dividend_yield": _shiller_src(d, "dividend_yield", "dividend_month", unavailable),
        "aaa_yield": f"FRED AAA, {aaa_asof}" if aaa is not None and aaa_asof
        else notes.get("aaa_yield", "FRED AAA, unavailable"),
    }
    m = MarketInputs(as_of=today, cape=d.get("cape"), sp500_earnings_yield=d.get("earnings_yield"),
                     sp500_dividend_yield=d.get("dividend_yield"), aaa_yield=aaa, sources=sources)
    return apply_overrides(m, cfg)
