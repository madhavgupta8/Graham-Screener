"""Graham defensive-investor screen: Chapter 14 criteria (RULES.md section 1B).

Every function has the signature (c, sector, cfg, as_of_year) -> CriterionResult.
All thresholds come from cfg; near-miss tolerance is screen.near_miss_tolerance
(Table 14-3 notes, p. 355; RULES.md Q11).
"""
from src.data.models import CompanyData
from src.metrics import (avg_eps, eps_for_growth, eps_growth, market_cap, pb, pe,
                         total_debt, working_capital)
from src.results import (CriterionResult, Status, check_count, check_max, check_min,
                         fail, insufficient, na)
from src.sectors import Sector

_FIN_NOTE = "not specified for financials (p. 361)"


def _tol(cfg: dict) -> float:
    return cfg["screen"]["near_miss_tolerance"]


def _avg3(c: CompanyData, cfg: dict) -> float | None:
    """3-year average diluted EPS ending at the latest fiscal year (C14-6, p. 349)."""
    if c.latest_fiscal_year is None:
        return None
    return avg_eps(c.eps_diluted, c.latest_fiscal_year, cfg["ch14"]["growth_avg_years"])


def crit_size(c: CompanyData, sector: Sector, cfg: dict, as_of_year: int) -> CriterionResult:
    """C14-1, p. 348 / Zweig p. 369: market value >= min_market_cap (all sectors but financial)."""
    rid = "C14-1"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    limit = cfg["ch14"]["min_market_cap"]
    return check_min(rid, market_cap(c), limit, _tol(cfg),
                     f"≥ {limit:,.0f} market value (C14-1, p. 369)",
                     "" if market_cap(c) is not None else "price or shares missing")


def crit_current_ratio(c: CompanyData, sector: Sector, cfg: dict, as_of_year: int) -> CriterionResult:
    """C14-2a, p. 348: current assets >= min_current_ratio x current liabilities (industrial only)."""
    rid = "C14-2a"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    if sector is Sector.UTILITY:
        return na(rid, "current-ratio test does not apply to utilities (C14-2c, p. 356)")
    limit = cfg["ch14"]["min_current_ratio"]
    thr = f"≥ {limit}× current liabilities (C14-2a, p. 348)"
    ca, cl = c.current_assets, c.current_liabilities
    if ca is None or cl is None:
        return insufficient(rid, thr, "current assets or liabilities missing")
    if cl <= 0:
        return fail(rid, None, thr, "current liabilities ≤ 0")
    return check_min(rid, ca / cl, limit, _tol(cfg), thr)


def crit_debt_vs_working_capital(c: CompanyData, sector: Sector, cfg: dict,
                                 as_of_year: int) -> CriterionResult:
    """C14-2b, p. 348: total debt (D-6) <= working capital (industrial only)."""
    rid = "C14-2b"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    if sector is Sector.UTILITY:
        return na(rid, "applies to industrials only (C14-2c, p. 356)")
    limit = cfg["ch14"]["max_ltdebt_to_ncav"]
    thr = f"≤ {limit}× working capital (C14-2b, p. 348)"
    debt, wc = total_debt(c, cfg), working_capital(c)
    if debt is None or wc is None:
        return insufficient(rid, thr, "debt or working capital missing")
    if wc <= 0:
        return fail(rid, None, thr, "working capital ≤ 0")
    return check_max(rid, debt / wc, limit, _tol(cfg), thr)


def crit_utility_debt_to_equity(c: CompanyData, sector: Sector, cfg: dict,
                                as_of_year: int) -> CriterionResult:
    """C14-2c, pp. 348, 356: debt <= max_debt_to_equity_utility x book equity (utilities only)."""
    rid = "C14-2c"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    if sector is not Sector.UTILITY:
        return na(rid, "applies to public utilities only")
    limit = cfg["ch14"]["max_debt_to_equity_utility"]
    thr = f"≤ {limit}× equity (C14-2c, p. 348)"
    debt = total_debt(c, cfg)
    if debt is None or c.equity is None:
        return insufficient(rid, thr, "debt or equity missing")
    if c.equity <= 0:
        return fail(rid, None, thr, "equity ≤ 0")
    return check_max(rid, debt / c.equity, limit, _tol(cfg), thr)


def crit_earnings_stability(c: CompanyData, sector: Sector, cfg: dict,
                            as_of_year: int) -> CriterionResult:
    """C14-3, p. 348: positive EPS in each of the last stability_years fiscal years."""
    rid = "C14-3"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    n = cfg["ch14"]["stability_years"]
    thr = f"EPS > 0 in {n} of {n} years (C14-3, p. 348)"
    end = c.latest_fiscal_year
    if end is None:
        return insufficient(rid, thr, "latest fiscal year unknown")
    years = range(end - n + 1, end + 1)
    have = [y for y in years if y in c.eps_diluted]
    if len(have) < n:
        return insufficient(rid, thr, f"{len(have)} of {n} years of EPS available")
    ok = sum(1 for y in years if c.eps_diluted[y] > 0)
    return check_count(rid, ok, n, _tol(cfg), thr, f"{ok} of {n} years with EPS > 0")


def crit_dividend_record(c: CompanyData, sector: Sector, cfg: dict,
                         as_of_year: int) -> CriterionResult:
    """C14-4, p. 348: dividends paid in each of the past dividend_years calendar years."""
    rid = "C14-4"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    n = cfg["ch14"]["dividend_years"]
    thr = f"dividends in {n} of {n} years (C14-4, p. 348)"
    first = as_of_year - n
    start = c.dividend_coverage_start
    if start is None or start > first:
        return insufficient(rid, thr, f"dividend source covers from {start}")
    ok = sum(1 for y in range(first, as_of_year) if c.dividends_by_year.get(y, 0) > 0)
    return check_count(rid, ok, n, _tol(cfg), thr, f"{ok} of {n} years with dividends")


def crit_earnings_growth(c: CompanyData, sector: Sector, cfg: dict,
                         as_of_year: int) -> CriterionResult:
    """C14-5, p. 348 (method p. 319): 3-yr average EPS up >= min_growth over 10 years."""
    rid = "C14-5"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    ch = cfg["ch14"]
    limit = ch["min_growth"]
    thr = f"≥ {limit:.4f} growth over {ch['growth_span_years']}y (C14-5, p. 348)"
    t = c.latest_fiscal_year
    if t is None:
        return insufficient(rid, thr, "latest fiscal year unknown")
    base = avg_eps(eps_for_growth(c), t - ch["growth_span_years"], ch["growth_avg_years"])
    if base is None:
        return insufficient(rid, thr, "EPS years missing for growth test")
    if base <= 0:
        return fail(rid, None, thr, "base-period average EPS ≤ 0")
    return check_min(rid, eps_growth(c, cfg), limit, _tol(cfg), thr)


def crit_pe_3yr(c: CompanyData, sector: Sector, cfg: dict, as_of_year: int) -> CriterionResult:
    """C14-6, p. 349: price <= max_pe_avg3 x average EPS of the past 3 years."""
    rid = "C14-6"
    limit = cfg["ch14"]["max_pe_avg3"]
    thr = f"≤ {limit}× avg EPS 3y (C14-6, p. 349)"
    avg3 = _avg3(c, cfg)
    if avg3 is None:
        return insufficient(rid, thr, "3-yr EPS history missing")
    if avg3 <= 0:
        return fail(rid, None, thr, "3-yr avg EPS ≤ 0")
    if c.price is None:
        return insufficient(rid, thr, "price missing")
    return check_max(rid, pe(c.price, avg3), limit, _tol(cfg), thr)


def crit_price_to_book(c: CompanyData, sector: Sector, cfg: dict,
                       as_of_year: int) -> CriterionResult:
    """C14-7, p. 349: P/B <= max_pb, or P/E(3y avg) x P/B <= max_pe_x_pb."""
    rid = "C14-7"
    max_pb, max_x = cfg["ch14"]["max_pb"], cfg["ch14"]["max_pe_x_pb"]
    thr = f"P/B ≤ {max_pb} or P/E×P/B ≤ {max_x} (C14-7, p. 349)"
    if c.equity is not None and c.equity <= 0:
        return fail(rid, None, thr, "equity ≤ 0")
    book = pb(c)
    if book is None:
        return insufficient(rid, thr, "price, shares or equity missing")
    pe_v = pe(c.price, _avg3(c, cfg))
    prod = None if pe_v is None else pe_v * book
    note = f"P/B={book:.2f}, PExPB={'n/a' if prod is None else f'{prod:.1f}'}"
    tol = _tol(cfg)
    if book <= max_pb or (prod is not None and prod <= max_x):
        status = Status.PASS
    elif book <= max_pb * (1 + tol) or (prod is not None and prod <= max_x * (1 + tol)):
        status = Status.NEAR_MISS
    else:
        status = Status.FAIL
    return CriterionResult(rid, status, book, thr, note)
