"""Graham metrics. Each returns None when inputs are missing; none raises on <= 0 inputs."""
import math

from src.data.models import CompanyData


def avg_eps(eps: dict[int, float], end_year: int, n: int) -> float | None:
    """C14-6, p. 349 / C14-5 method p. 319: mean EPS of end_year-n+1..end_year; None if any year missing."""
    years = range(end_year - n + 1, end_year + 1)
    if n <= 0 or any(y not in eps for y in years):
        return None
    return sum(eps[y] for y in years) / n


def market_cap(c: CompanyData) -> float | None:
    """C14-1, [Z] p. 369 / [G] p. 348: price x shares outstanding."""
    if c.price is None or c.shares_outstanding is None:
        return None
    return c.price * c.shares_outstanding


def total_debt(c: CompanyData, cfg: dict) -> float | None:
    """D-6, p. 122: long-term debt plus the components enabled under debt.include_*.

    Missing components count as 0; None only if every involved component is missing.
    """
    d = cfg["debt"]
    parts = [c.long_term_debt]
    if d["include_current_portion"]:
        parts.append(c.current_portion_ltd)
    if d["include_short_term_borrowings"]:
        parts.append(c.short_term_borrowings)
    if d["include_lease_liabilities"]:
        parts.append(c.lease_liabilities)
    present = [p for p in parts if p is not None]
    return sum(present) if present else None


def working_capital(c: CompanyData) -> float | None:
    """C14-2b, p. 348: current assets minus current liabilities (working capital, not NCAV; see D-8)."""
    if c.current_assets is None or c.current_liabilities is None:
        return None
    return c.current_assets - c.current_liabilities


def pe(price: float | None, eps: float | None) -> float | None:
    """C14-6, p. 349: price / EPS; None if either is missing or EPS <= 0."""
    if price is None or eps is None or eps <= 0:
        return None
    return price / eps


def pb(c: CompanyData) -> float | None:
    """C14-7, p. 349: market cap / equity; None if equity missing or <= 0."""
    mc = market_cap(c)
    if mc is None or c.equity is None or c.equity <= 0:
        return None
    return mc / c.equity


def tangible_book(c: CompanyData) -> float | None:
    """C8-1, [Z] p. 198 fn / pp. 199-200: equity - goodwill - intangibles; None if equity missing."""
    if c.equity is None:
        return None
    return c.equity - (c.goodwill or 0.0) - (c.intangibles or 0.0)


def tbv_per_share(c: CompanyData) -> float | None:
    """C8-1, [Z] p. 198 fn: tangible book / shares outstanding; None if missing or shares <= 0."""
    tbv = tangible_book(c)
    if tbv is None or c.shares_outstanding is None or c.shares_outstanding <= 0:
        return None
    return tbv / c.shares_outstanding


def p_tbv(c: CompanyData) -> float | None:
    """C8-1, pp. 199-200: market cap / tangible book (equity - goodwill - intangibles); None if <= 0."""
    mc, tbv = market_cap(c), tangible_book(c)
    if mc is None or tbv is None or tbv <= 0:
        return None
    return mc / tbv


def graham_number(eps_avg3: float | None, c: CompanyData, max_pe_x_pb: float) -> float | None:
    """C14-7G, derived from C14-7 p. 349: sqrt(max_pe_x_pb x EPS_avg3 x book value per share).

    The highest price at which P/E x P/B <= max_pe_x_pb. Book value per D-5 (equity as reported).
    None if any input is missing or EPS, equity or shares are <= 0.
    """
    if (eps_avg3 is None or eps_avg3 <= 0 or c.equity is None or c.equity <= 0
            or c.shares_outstanding is None or c.shares_outstanding <= 0):
        return None
    return math.sqrt(max_pe_x_pb * eps_avg3 * c.equity / c.shares_outstanding)


def ncav(c: CompanyData) -> float | None:
    """D-8, pp. 33, 169, 390-391: current assets - all liabilities - preferred stock.

    None if current assets, liabilities or preferred stock is missing. A missing preferred-stock
    figure is not available, not 0 (Decision Q24).
    """
    if c.current_assets is None or c.total_liabilities is None or c.preferred_stock is None:
        return None
    return c.current_assets - c.total_liabilities - c.preferred_stock


def ncav_per_share(c: CompanyData) -> float | None:
    """C15-1, D-8, pp. 390-391: NCAV / shares outstanding; None if missing or shares <= 0."""
    v = ncav(c)
    if v is None or c.shares_outstanding is None or c.shares_outstanding <= 0:
        return None
    return v / c.shares_outstanding


def eps_for_growth(c: CompanyData) -> dict[int, float]:
    """D-7, p. 319 / [EXT] FASB ASU 2015-01: continuing-ops diluted EPS where present, else diluted EPS."""
    merged = dict(c.eps_diluted)
    merged.update(c.eps_cont_ops_diluted)
    return merged


def eps_growth(c: CompanyData, cfg: dict) -> float | None:
    """C14-5, p. 348 / method p. 319: recent-average EPS over the average `span` years earlier, minus 1.

    None if the fiscal year is unknown, any year is missing, or the base average is <= 0.
    """
    t = c.latest_fiscal_year
    if t is None:
        return None
    n = cfg["ch14"]["growth_avg_years"]
    span = cfg["ch14"]["growth_span_years"]
    eps = eps_for_growth(c)
    end = avg_eps(eps, t, n)
    base = avg_eps(eps, t - span, n)
    if end is None or base is None or base <= 0:
        return None
    return end / base - 1


def stability_index(eps: dict[int, float], end_year: int, years: int = 10) -> float | None:
    """D-4, p. 333: worst EPS_y / avg(EPS_{y-3..y-1}) over the last `years` years, capped at 1.0.

    Years lacking four years of data or with a non-positive prior-3 average are skipped;
    None if no year qualifies.
    """
    ratios = []
    for y in range(end_year - years + 1, end_year + 1):
        if any(k not in eps for k in (y, y - 1, y - 2, y - 3)):
            continue
        prior = (eps[y - 1] + eps[y - 2] + eps[y - 3]) / 3
        if prior > 0:
            ratios.append(eps[y] / prior)
    return min(1.0, min(ratios)) if ratios else None


def earnings_yield_avg3(c: CompanyData, years: int = 3) -> float | None:
    """C14-6, p. 349: average diluted EPS over `years` years divided by price."""
    if c.latest_fiscal_year is None or c.price is None or c.price <= 0:
        return None
    avg = avg_eps(c.eps_diluted, c.latest_fiscal_year, years)
    return None if avg is None else avg / c.price
