"""Graham defensive-investor screen: Chapter 14 criteria (RULES.md section 1B).

Every function has the signature (c, sector, cfg, as_of_year) -> CriterionResult.
All thresholds come from cfg; near-miss tolerance is screen.near_miss_tolerance
(Table 14-3 notes, p. 355; RULES.md Q11).
"""
from dataclasses import dataclass

from src.data.models import CompanyData
from src.metrics import (avg_eps, earnings_yield_avg3, eps_for_growth, eps_growth,
                         market_cap, p_tbv, pb, pe, stability_index, total_debt,
                         working_capital)
from src.results import (CriterionResult, Status, check_count, check_max, check_min,
                         fail, insufficient, na, overall_status)
from src.sectors import Sector, classify_sector, is_railroad

_FIN_NOTE = "not specified for financials (p. 361)"


def _tol(cfg: dict) -> float:
    return cfg["screen"]["near_miss_tolerance"]


def _avg3(c: CompanyData, cfg: dict) -> float | None:
    """3-year average diluted EPS ending at the latest fiscal year (C14-6, p. 349)."""
    if c.latest_fiscal_year is None:
        return None
    return avg_eps(c.eps_diluted, c.latest_fiscal_year, cfg["ch14"]["growth_avg_years"])


_BAD_PRICE = "price missing or ≤ 0"


def _no_price(c: CompanyData) -> bool:
    """True when price is None or ≤ 0 (guards price-based criteria against false PASS)."""
    return c.price is None or c.price <= 0


def crit_size(c: CompanyData, sector: Sector, cfg: dict, as_of_year: int) -> CriterionResult:
    """C14-1, p. 348 / Zweig p. 369: market value >= min_market_cap (all sectors but financial)."""
    rid = "C14-1"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    limit = cfg["ch14"]["min_market_cap"]
    if _no_price(c):
        return insufficient(rid, f"≥ {limit:,.0f} market value (C14-1, p. 369)", _BAD_PRICE)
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


def _dividend_record(c: CompanyData, rid: str, cite: str, n: int, cfg: dict,
                     as_of_year: int) -> CriterionResult:
    """Shared by C14-4 and C5-3 (p. 348 / p. 115): dividends in each of the past n calendar years.

    Dividend history that does not reach back far enough is INSUFFICIENT_DATA, not FAIL.
    """
    thr = f"dividends in {n} of {n} years ({cite}, p. 348)" if rid == "C14-4" \
        else f"dividends in {n} of {n} years ({cite}, p. 115)"
    first = as_of_year - n
    start = c.dividend_coverage_start
    if start is None or start > first:
        return insufficient(rid, thr, f"dividend source covers from {start}")
    ok = sum(1 for y in range(first, as_of_year) if c.dividends_by_year.get(y, 0) > 0)
    return check_count(rid, ok, n, _tol(cfg), thr, f"{ok} of {n} years with dividends")


def crit_dividend_record(c: CompanyData, sector: Sector, cfg: dict,
                         as_of_year: int) -> CriterionResult:
    """C14-4, p. 348: dividends paid in each of the past dividend_years calendar years."""
    rid = "C14-4"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    return _dividend_record(c, rid, "C14-4", cfg["ch14"]["dividend_years"], cfg, as_of_year)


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
    if _no_price(c):
        return insufficient(rid, thr, _BAD_PRICE)
    avg3 = _avg3(c, cfg)
    if avg3 is None:
        return insufficient(rid, thr, "3-yr EPS history missing")
    if avg3 <= 0:
        return fail(rid, None, thr, "3-yr avg EPS ≤ 0")
    return check_max(rid, pe(c.price, avg3), limit, _tol(cfg), thr)


def crit_price_to_book(c: CompanyData, sector: Sector, cfg: dict,
                       as_of_year: int) -> CriterionResult:
    """C14-7, p. 349: P/B <= max_pb, or P/E(3y avg) x P/B <= max_pe_x_pb."""
    rid = "C14-7"
    max_pb, max_x = cfg["ch14"]["max_pb"], cfg["ch14"]["max_pe_x_pb"]
    thr = f"P/B ≤ {max_pb} or P/E×P/B ≤ {max_x} (C14-7, p. 349)"
    if _no_price(c):
        return insufficient(rid, thr, _BAD_PRICE)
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


# ---------------------------------------------------------------- Chapter 5 (RULES.md 1A)

_PROMINENCE_NOTE = ("Graham: arbitrary guide, not to be insisted upon (p. 123); "
                    "peers limited to universe")
_RAILROAD_NOTE = ("railroad: screened as an industrial; Graham sees no compelling reason "
                  "to own railroads (p. 362)")


def crit_c5_large(c: CompanyData, sector: Sector, cfg: dict, as_of_year: int) -> CriterionResult:
    """C5-2a, p. 123 / Zweig fn: market cap >= ch5.min_market_cap (non-financials)."""
    rid = "C5-2a"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    limit = cfg["ch5"]["min_market_cap"]
    if _no_price(c):
        return insufficient(rid, f"≥ {limit:,.0f} market cap (C5-2a, p. 123)", _BAD_PRICE)
    mc = market_cap(c)
    return check_min(rid, mc, limit, _tol(cfg), f"≥ {limit:,.0f} market cap (C5-2a, p. 123)",
                     "" if mc is not None else "price or shares missing")


def crit_c5_prominent(c: CompanyData, peers: list[CompanyData], cfg: dict) -> CriterionResult:
    """C5-2b, p. 123: revenue rank within the 2-digit-SIC peers in the universe, as rank / n."""
    rid = "C5-2b"
    if classify_sector(c.sic, cfg) is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    q, min_peers = cfg["ch5"]["prominence_quantile"], cfg["ch5"]["min_peers"]
    thr = f"rank/peers ≤ {q} by revenue within 2-digit SIC (C5-2b, p. 123)"
    if c.sic is None or c.revenue is None:
        return insufficient(rid, thr, f"SIC or revenue missing. {_PROMINENCE_NOTE}")
    group = [p for p in peers if p.sic is not None and p.sic // 100 == c.sic // 100
             and p.revenue is not None and p is not c]
    revs = sorted([p.revenue for p in group] + [c.revenue], reverse=True)
    n = len(revs)
    if n < min_peers:
        return insufficient(rid, thr, f"{n} peers with revenue (< {min_peers}). {_PROMINENCE_NOTE}")
    rank = revs.index(c.revenue) + 1
    return check_max(rid, rank / n, q, _tol(cfg), thr, f"rank {rank} of {n}. {_PROMINENCE_NOTE}")


def crit_c5_conservative_financing(c: CompanyData, sector: Sector, cfg: dict,
                                   as_of_year: int) -> CriterionResult:
    """C5-2c, p. 122: equity / (equity + total debt D-6) >= 50% industrial, 30% utility."""
    rid = "C5-2c"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    key = "utility" if sector is Sector.UTILITY else "industrial"
    limit = cfg["ch5"]["min_equity_to_cap"][key]
    thr = f"equity ≥ {limit:.0%} of capitalization ({key}, C5-2c, p. 122)"
    debt = total_debt(c, cfg)
    if debt is None or c.equity is None:
        return insufficient(rid, thr, "debt or equity missing")
    if c.equity <= 0:
        return fail(rid, None, thr, "equity ≤ 0")
    return check_min(rid, c.equity / (c.equity + debt), limit, _tol(cfg), thr)


def crit_c5_dividend_record(c: CompanyData, sector: Sector, cfg: dict,
                            as_of_year: int) -> CriterionResult:
    """C5-3, p. 115: dividends in each of the past ch5.dividend_years years (same logic as C14-4)."""
    rid = "C5-3"
    if sector is Sector.FINANCIAL:
        return na(rid, _FIN_NOTE)
    return _dividend_record(c, rid, rid, cfg["ch5"]["dividend_years"], cfg, as_of_year)


def crit_c5_pe_7yr(c: CompanyData, sector: Sector, cfg: dict, as_of_year: int) -> CriterionResult:
    """C5-4a, p. 115: price <= max_pe_avg7 x average EPS of the past avg_years years."""
    rid = "C5-4a"
    n, limit = cfg["ch5"]["avg_years"], cfg["ch5"]["max_pe_avg7"]
    thr = f"≤ {limit}× avg EPS {n}y (C5-4a, p. 115)"
    if _no_price(c):
        return insufficient(rid, thr, _BAD_PRICE)
    if c.latest_fiscal_year is None:
        return insufficient(rid, thr, "latest fiscal year unknown")
    avg = avg_eps(c.eps_diluted, c.latest_fiscal_year, n)
    if avg is None:
        return insufficient(rid, thr, f"{n}-yr EPS history missing")
    if avg <= 0:
        return fail(rid, None, thr, f"{n}-yr avg EPS ≤ 0")
    return check_max(rid, pe(c.price, avg), limit, _tol(cfg), thr)


def crit_c5_pe_ttm(c: CompanyData, sector: Sector, cfg: dict, as_of_year: int) -> CriterionResult:
    """C5-4b, p. 115: price <= max_pe_ttm x EPS of the last 12 months."""
    rid = "C5-4b"
    limit = cfg["ch5"]["max_pe_ttm"]
    thr = f"≤ {limit}× TTM EPS (C5-4b, p. 115)"
    if _no_price(c):
        return insufficient(rid, thr, _BAD_PRICE)
    if c.eps_ttm is None:
        return insufficient(rid, thr, "TTM EPS missing")
    if c.eps_ttm <= 0:
        return fail(rid, None, thr, "TTM EPS ≤ 0")
    return check_max(rid, pe(c.price, c.eps_ttm), limit, _tol(cfg), thr)


def info_near_tangible_book(c: CompanyData, cfg: dict) -> CriterionResult:
    """C8-1, pp. 199-200: price / tangible book <= ch8.max_p_tbv. Informational only."""
    rid = "C8-1"
    limit = cfg["ch8"]["max_p_tbv"]
    v = p_tbv(c)
    return check_max(rid, v, limit, _tol(cfg), f"≤ {limit}× tangible book (C8-1, pp. 199–200 (informational))",
                     "" if v is not None else "tangible book ≤ 0 or missing")


@dataclass
class ScreenRow:
    """One screened company: C14 + C5 results, informational flags and notes."""
    ticker: str
    name: str
    sector: Sector
    overall: Status
    ch5_overall: Status
    results: list[CriterionResult]
    info: list[CriterionResult]
    stability_index: float | None
    notes: list[str]


def screen_company(c: CompanyData, peers: list[CompanyData], cfg: dict,
                   as_of_year: int) -> ScreenRow:
    """Chapter 14 (C14-1..7) and Chapter 5 (C5-2a..4b) screens; C8-1 is informational only."""
    sector = classify_sector(c.sic, cfg)
    c14 = [f(c, sector, cfg, as_of_year) for f in (
        crit_size, crit_current_ratio, crit_debt_vs_working_capital,
        crit_utility_debt_to_equity, crit_earnings_stability, crit_dividend_record,
        crit_earnings_growth, crit_pe_3yr, crit_price_to_book)]
    c5 = [crit_c5_large(c, sector, cfg, as_of_year), crit_c5_prominent(c, peers, cfg),
          *[f(c, sector, cfg, as_of_year) for f in (
              crit_c5_conservative_financing, crit_c5_dividend_record,
              crit_c5_pe_7yr, crit_c5_pe_ttm)]]
    si = None if c.latest_fiscal_year is None else stability_index(
        c.eps_diluted, c.latest_fiscal_year, cfg["ch14"]["stability_years"])
    notes = ([_RAILROAD_NOTE] if is_railroad(c.sic, cfg) else []) + list(c.notes)
    return ScreenRow(c.ticker, c.name, sector, overall_status(c14), overall_status(c5),
                     c14 + c5, [info_near_tangible_book(c, cfg)], si, notes)


def screen_universe(companies: list[CompanyData], cfg: dict, as_of_year: int) -> list[ScreenRow]:
    """Screen every company with the whole universe as the C5-2b peer group."""
    return [screen_company(c, companies, cfg, as_of_year) for c in companies]


def check_diversification(n_pass: int, cfg: dict) -> CriterionResult:
    """P-1, pp. 114, 515: PASS if warn_below <= n_pass <= warn_above."""
    p = cfg["portfolio"]
    lo, hi, target = p["warn_below"], p["warn_above"], p["target_issues"]
    thr = f"{lo}–{hi} issues, target {target} (P-1, pp. 114, 515)"
    status = Status.PASS if lo <= n_pass <= hi else Status.FAIL
    return CriterionResult("P-1", status, n_pass, thr, f"{n_pass} issues; target {target}")


def check_portfolio_earnings_yield(companies: list[CompanyData],
                                   aaa_yield: float | None) -> CriterionResult:
    """C14-P1, p. 350: equal-weight mean 3-yr earnings yield >= Aaa bond yield.

    The tolerance is the literal 0.0 because it is a rule property: Graham states
    no tolerance for this test.
    """
    rid = "C14-P1"
    thr = "≥ Aaa bond yield (C14-P1, p. 350)"
    if aaa_yield is None:
        return insufficient(rid, thr, "Aaa yield missing")
    ys = [y for y in (earnings_yield_avg3(c) for c in companies) if y is not None]
    if not ys:
        return insufficient(rid, thr, "no companies with a usable earnings yield")
    return check_min(rid, sum(ys) / len(ys), aaa_yield, 0.0, thr,
                     f"{len(ys)} companies, equal-weighted")
