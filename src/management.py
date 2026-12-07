"""Management quality checks for the one-stock check (RULES.md section 5B, MG-1a..MG-5b).

Graham judged managers by results: question them when results are unsatisfactory, poorer than
similar companies', or leave the price low for a long time ([G] Ch. 19, p. 487). Each check
returns a CriterionResult whose `note` is a one-line plain-language summary. None of these
checks changes the Chapter 14 or Chapter 5 result. Thresholds live in config.yaml `management`.
"""
from statistics import median

from src.data.models import CompanyData
from src.metrics import market_cap
from src.results import (CriterionResult, Status, check_max, check_min, insufficient, na)
from src.sectors import Sector

MANUAL_IDS = ("MG-2e", "MG-3d", "MG-4a", "MG-4b", "MG-4c")
_FIN = "not meaningful for banks and insurers"


def _tol(cfg: dict) -> float:
    return cfg["screen"]["near_miss_tolerance"]


def _m(cfg: dict) -> dict:
    return cfg["management"]


def _window(c: CompanyData, cfg: dict) -> list[int]:
    """RULES 5B: the last management.years fiscal years ending at the latest fiscal year."""
    if c.latest_fiscal_year is None:
        return []
    n = _m(cfg)["years"]
    return list(range(c.latest_fiscal_year - n + 1, c.latest_fiscal_year + 1))


def _series(c: CompanyData, key: str) -> dict[int, float]:
    return c.history.get(key) or {}


def _money(v: float) -> str:
    a = abs(v)
    for size, unit in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if a >= size:
            return f"${v / size:.1f}{unit}"
    return f"${v:,.0f}"


def _pct(v: float) -> str:
    return f"{v * 100:.0f}%"


def _with(r: CriterionResult, rule_id: str, note: str) -> CriterionResult:
    """Copy a reused result under its MG ID with a one-line summary."""
    return CriterionResult(rule_id, r.status, r.value, r.threshold, note)


def roe_by_year(c: CompanyData) -> dict[int, float]:
    """MG-1d (RULES 5B): net income / year-end equity, for years with equity > 0."""
    ni, eq = _series(c, "net_income"), _series(c, "equity")
    return {y: ni[y] / eq[y] for y in ni if y in eq and eq[y] > 0}


# ---------- 1. Track record ----------

def mg_reused_record(results: dict[str, CriterionResult]) -> list[CriterionResult]:
    """MG-1a/1b/1c (RULES 5B): C14-3, C14-5, C14-4 (p. 348) restated as one-line summaries."""
    out = []
    r = results.get("C14-3")
    if r:
        out.append(_with(r, "MG-1a", r.note or "Same as the profit-each-year test (C14-3)."))
    r = results.get("C14-5")
    if r:
        txt = (f"Earnings per share grew {_pct(r.value)} over 10 years (3-year averages)."
               if r.value is not None else r.note or "Same as the earnings growth test (C14-5).")
        out.append(_with(r, "MG-1b", txt))
    r = results.get("C14-4")
    if r:
        out.append(_with(r, "MG-1c", r.note or "Same as the dividend record test (C14-4)."))
    return out


def mg_roe_vs_peers(c: CompanyData, peers: list[CompanyData], cfg: dict) -> CriterionResult:
    """MG-1d (RULES 5B; [G] p. 487 test 2): share of window years with ROE >= the peers' median ROE."""
    rid, m = "MG-1d", _m(cfg)
    thr = f"ROE ≥ peer median in ≥ {_pct(m['min_share_years_above_peers'])} of years (MG-1d)"
    if c.sic is None:
        return insufficient(rid, thr, "Industry (SIC) unknown, so there are no peers to compare.")
    group = [p for p in peers if p.sic is not None and p.sic // 100 == c.sic // 100 and p.ticker != c.ticker]
    own, peer_roes = roe_by_year(c), [roe_by_year(p) for p in group]
    above, compared, mine, theirs = 0, 0, [], []
    for y in _window(c, cfg):
        others = [r[y] for r in peer_roes if y in r]
        if y not in own or len(others) < m["min_peers"]:
            continue
        compared += 1
        med = median(others)
        above += own[y] >= med
        mine.append(own[y])
        theirs.append(med)
    if len(group) < m["min_peers"]:
        names = ", ".join(p.ticker for p in group) or "none"
        return insufficient(rid, thr, f"Only {len(group)} same-industry stocks in your list ({names}); "
                                      f"the comparison needs {m['min_peers']}.")
    if compared < m["min_years"]:
        return insufficient(rid, thr, f"Only {compared} years with return on equity for the company "
                                      f"and at least {m['min_peers']} peers.")
    note = (f"Return on equity beat the peer median in {above} of {compared} years "
            f"(average {_pct(sum(mine) / compared)} vs. {_pct(sum(theirs) / compared)}; "
            f"{len(group)} peers in your list).")
    return check_min(rid, above / compared, m["min_share_years_above_peers"], _tol(cfg), thr, note)


def mg_margin_trend(c: CompanyData, sector: Sector, cfg: dict) -> CriterionResult:
    """MG-1e (RULES 5B): avg operating margin of the last n window years / of the first n."""
    rid, m = "MG-1e", _m(cfg)
    if sector is Sector.FINANCIAL:
        return na(rid, f"Operating margin is {_FIN}.")
    thr = f"recent margin ≥ {m['min_margin_ratio']}× early margin (MG-1e)"
    oi, rev = _series(c, "operating_income"), _series(c, "revenue")
    years = [y for y in _window(c, cfg) if y in oi and rev.get(y, 0) > 0]
    n = m["margin_avg_years"]
    if len(years) < max(m["min_years"], 2 * n):
        return insufficient(rid, thr, f"Operating income and revenue found for {len(years)} years only.")
    margin = {y: oi[y] / rev[y] for y in years}
    early = sum(margin[y] for y in years[:n]) / n
    late = sum(margin[y] for y in years[-n:]) / n
    note = f"Operating margin {_pct(late)} recently vs. {_pct(early)} in {years[0]}–{years[n - 1]}."
    if early <= 0:
        return insufficient(rid, thr, note + " Early margin ≤ 0, so no ratio.")
    return check_min(rid, late / early, m["min_margin_ratio"], _tol(cfg), thr, note)


# ---------- 2. Use of shareholders' money ----------

def retained_start(c: CompanyData, cfg: dict) -> tuple[int, str, float] | None:
    """MG-2a (RULES 5B): (start fiscal year, first cover-page date after its year end, shares then)."""
    if c.latest_fiscal_year is None:
        return None
    fy = c.latest_fiscal_year - _m(cfg)["retained_years"]
    end = c.fy_ends.get(fy)
    if end is None:
        return None
    later = sorted(d for d in c.cover_shares if d > end)
    return (fy, later[0], c.cover_shares[later[0]]) if later else None


def mg_retained_earnings(c: CompanyData, cfg: dict, past_close: tuple[str, float] | None) -> CriterionResult:
    """MG-2a (RULES 5B, [U] Buffett's extension): market value added per $1 of earnings retained."""
    rid, m = "MG-2a", _m(cfg)
    k = m["retained_years"]
    thr = f"≥ ${m['min_value_per_retained_dollar']:.2f} of market value per $1 retained over {k} years (MG-2a)"
    start, now = retained_start(c, cfg), market_cap(c)
    if start is None or now is None:
        return insufficient(rid, thr, f"Share count from {k} years ago or today's market value is missing.")
    if past_close is None:
        return insufficient(rid, thr, f"No price for {start[1]} (the free IEX price history starts about 2020).")
    fy0 = start[0]
    years = range(fy0 + 1, c.latest_fiscal_year + 1)
    ni, div = _series(c, "net_income"), _series(c, "dividends_paid")
    if any(y not in ni for y in years):
        return insufficient(rid, thr, f"Net income missing for some of the last {k} years.")
    retained = sum(ni[y] for y in years) - sum(div.get(y, 0.0) for y in years)
    gain = now - past_close[1] * start[2]
    if retained <= 0:
        return na(rid, f"The company paid out all it earned over {k} years "
                       f"(retained {_money(retained)}), so there is nothing to test.")
    note = (f"Kept {_money(retained)} of profit over {k} years; market value changed by {_money(gain)} "
            f"(${gain / retained:.2f} per $1 kept).")
    return check_min(rid, gain / retained, m["min_value_per_retained_dollar"], _tol(cfg), thr, note)


def mg_share_count(c: CompanyData, cfg: dict) -> CriterionResult:
    """MG-2b (RULES 5B; [Z] pp. 306, 507-508): diluted shares, last window year / first."""
    rid, m = "MG-2b", _m(cfg)
    thr = f"shares now ≤ {m['max_share_ratio']}× shares at the start (MG-2b)"
    sh = _series(c, "diluted_shares")
    years = [y for y in _window(c, cfg) if sh.get(y, 0) > 0]
    if len(years) < 2 or years[-1] - years[0] + 1 < m["min_years"]:
        return insufficient(rid, thr, "Diluted share counts missing for too many years.")
    ratio = sh[years[-1]] / sh[years[0]]
    lo, hi = m["split_guard"]
    note = f"Diluted shares {'fell' if ratio < 1 else 'rose'} {_pct(abs(ratio - 1))} from {years[0]} to {years[-1]}."
    if not lo <= ratio <= hi:
        return insufficient(rid, thr, note + " That big a change may be a stock split; check by hand.")
    return check_max(rid, ratio, m["max_share_ratio"], _tol(cfg), thr, note)


def mg_impairments(c: CompanyData, cfg: dict) -> CriterionResult:
    """MG-2c (RULES 5B; [Z] p. 505): goodwill impairments over the window / latest equity."""
    rid, m = "MG-2c", _m(cfg)
    thr = f"write-downs ≤ {_pct(m['max_impairment_to_equity'])} of equity (MG-2c)"
    gi = _series(c, "goodwill_impairment")
    hits = {y: gi[y] for y in _window(c, cfg) if gi.get(y, 0) > 0}
    total = sum(hits.values())
    if not hits:
        return CriterionResult(rid, Status.PASS, 0.0, thr, "No goodwill write-downs reported in the last 10 years.")
    if c.equity is None or c.equity <= 0:
        return insufficient(rid, thr, f"Wrote down {_money(total)} of goodwill; equity missing or ≤ 0.")
    note = (f"Wrote down {_money(total)} of goodwill in {len(hits)} year(s) "
            f"({_pct(total / c.equity)} of today's equity).")
    return check_max(rid, total / c.equity, m["max_impairment_to_equity"], _tol(cfg), thr, note)


def mg_dividend_policy(c: CompanyData, results: dict[str, CriterionResult], cfg: dict) -> CriterionResult:
    """MG-2d (RULES 5B; [G] Ch. 19, p. 492): payout ≈ two-thirds, or reinvested profits raised EPS (C14-5)."""
    rid, m = "MG-2d", _m(cfg)
    n = m["payout_years"]
    thr = f"payout ≥ {_pct(m['normal_payout'])}, or EPS growth passes C14-5 (MG-2d, p. 492)"
    if c.latest_fiscal_year is None:
        return insufficient(rid, thr, "Latest fiscal year unknown.")
    years = range(c.latest_fiscal_year - n + 1, c.latest_fiscal_year + 1)
    ni, div = _series(c, "net_income"), _series(c, "dividends_paid")
    if any(y not in ni for y in years):
        return insufficient(rid, thr, f"Net income missing for some of the last {n} years.")
    earned = sum(ni[y] for y in years)
    if earned <= 0:
        return insufficient(rid, thr, f"Net loss over the last {n} years, so no payout ratio.")
    payout = sum(div.get(y, 0.0) for y in years) / earned
    note = f"Paid out {_pct(payout)} of profit as dividends over {n} years."
    r = check_min(rid, payout, m["normal_payout"], _tol(cfg), thr, note)
    growth = results.get("C14-5")
    if r.status is not Status.PASS and growth is not None and growth.status is Status.PASS:
        return CriterionResult(rid, Status.PASS, payout, thr, note + " Low payout, but the kept profit grew earnings per share.")
    return r


def mg_buyback_timing(c: CompanyData, cfg: dict) -> CriterionResult:
    """MG-2e (RULES 5B; [Z] pp. 506-508): MANUAL; summary gives recent buyback dollars."""
    rid, k = "MG-2e", _m(cfg)["retained_years"]
    bb = _series(c, "buybacks")
    yrs = [] if c.latest_fiscal_year is None else range(c.latest_fiscal_year - k + 1, c.latest_fiscal_year + 1)
    spent = sum(bb.get(y, 0.0) for y in yrs)
    lead = f"Spent {_money(spent)} on buybacks in {k} years. " if spent else "No buybacks reported recently. "
    return CriterionResult(rid, Status.MANUAL, spent or None, "",
                           lead + "Check they bought when the P/E was low, not at peaks.")


# ---------- 3. Honesty and accounting ----------

def mg_recurring_charges(c: CompanyData, cfg: dict) -> CriterionResult:
    """MG-3a (RULES 5B; [Z] pp. 322, 329): window years with restructuring charges."""
    rid, m = "MG-3a", _m(cfg)
    thr = f"restructuring charges in ≤ {m['max_charge_years']} of {m['years']} years (MG-3a)"
    rc = _series(c, "restructuring")
    hits = [y for y in _window(c, cfg) if rc.get(y, 0) > 0]
    if not hits:
        return CriterionResult(rid, Status.PASS, 0, thr, "No restructuring charges reported under the standard tag.")
    note = f"Took restructuring (\"one-time\") charges in {len(hits)} of the last {m['years']} years."
    return check_max(rid, len(hits), m["max_charge_years"], _tol(cfg), thr, note)


def mg_cash_vs_profit(c: CompanyData, sector: Sector, cfg: dict) -> CriterionResult:
    """MG-3b (RULES 5B): sum of free cash flow / sum of net income over the window."""
    rid, m = "MG-3b", _m(cfg)
    if sector is Sector.FINANCIAL:
        return na(rid, f"Free cash flow is {_FIN}.")
    thr = f"free cash flow ≥ {_pct(m['min_fcf_to_net_income'])} of net income (MG-3b)"
    cfo, capex, ni = _series(c, "cfo"), _series(c, "capex"), _series(c, "net_income")
    years = [y for y in _window(c, cfg) if y in cfo and y in capex and y in ni]
    if len(years) < m["min_years"]:
        return insufficient(rid, thr, f"Cash flow and net income found for {len(years)} years only.")
    fcf, earned = sum(cfo[y] - capex[y] for y in years), sum(ni[y] for y in years)
    if earned <= 0:
        return insufficient(rid, thr, f"Net loss over {len(years)} years, so no ratio.")
    note = f"Free cash flow was {_pct(fcf / earned)} of net income over {len(years)} years."
    return check_min(rid, fcf / earned, m["min_fcf_to_net_income"], _tol(cfg), thr, note)


_RANK = {Status.FAIL: 0, Status.INSUFFICIENT_DATA: 1, Status.NEAR_MISS: 2, Status.PASS: 3}


def mg_debt(results: dict[str, CriterionResult]) -> CriterionResult:
    """MG-3c (RULES 5B; [G] p. 348): worst of C14-2a, C14-2b, C14-2c."""
    rs = [results[k] for k in ("C14-2a", "C14-2b", "C14-2c") if k in results and results[k].status in _RANK]
    if not rs:
        return na("MG-3c", "Graham's debt tests do not apply to this sector.")
    worst = min(rs, key=lambda r: _RANK[r.status])
    parts = []
    if "C14-2a" in results and results["C14-2a"].value is not None:
        parts.append(f"current ratio {results['C14-2a'].value:.1f}×")
    if "C14-2b" in results and results["C14-2b"].value is not None:
        parts.append(f"long-term debt {results['C14-2b'].value:.2f}× working capital")
    if "C14-2c" in results and results["C14-2c"].value is not None:
        parts.append(f"debt {results['C14-2c'].value:.2f}× equity")
    note = ("Debt: " + ", ".join(parts) + ".") if parts else (worst.note or "Debt data missing.")
    return CriterionResult("MG-3c", worst.status, worst.value, worst.threshold, note)


def mg_manual() -> list[CriterionResult]:
    """MG-3d, MG-4a..4c (RULES 5B): read the filings; the page links to them on EDGAR."""
    m = Status.MANUAL
    return [
        CriterionResult("MG-3d", m, None, "", "Read the annual letter and accounting notes. Are mistakes explained plainly? Any method changes?"),
        CriterionResult("MG-4a", m, None, "", "Do managers own a real stake, and do insiders buy more than they sell? (Form 4)"),
        CriterionResult("MG-4b", m, None, "", "Is pay tied to per-share value or return on capital, not just revenue or EPS? (proxy, DEF 14A)"),
        CriterionResult("MG-4c", m, None, "", "Few or no deals between the company and its insiders? (proxy, \"certain transactions\")"),
    ]


# ---------- 5. Graham's two questions ----------

def mg_question_price(results: dict[str, CriterionResult]) -> CriterionResult:
    """MG-5a (RULES 5B; [G] p. 487 test 3): is the price low vs. results and assets? From C14-6, C14-7."""
    pe, pb = results.get("C14-6"), results.get("C14-7")
    if pe is None or pb is None or pe.value is None or pb.value is None:
        return CriterionResult("MG-5a", Status.INFO, None, "", "Not enough data to compare the price with earnings and book value.")
    low = pe.status is Status.PASS and pb.status is Status.PASS
    txt = (f"{'Yes' if low else 'No'}: P/E {pe.value:.1f}× (3-yr average earnings), price to book {pb.value:.2f}×."
           + (" If it stays low for years, management may be the cause." if low else ""))
    return CriterionResult("MG-5a", Status.INFO, None, "", txt)


def mg_question_peers(roe: CriterionResult) -> CriterionResult:
    """MG-5b (RULES 5B; [G] p. 487 test 2): are results poor vs. similar companies? From MG-1d."""
    if roe.status in (Status.PASS, Status.NEAR_MISS):
        txt = "No: return on equity has kept up with similar companies in your list."
    elif roe.status is Status.FAIL:
        txt = "Yes: return on equity has trailed similar companies in your list. Graham says to question management."
    else:
        txt = "Not known: too few similar companies in your list to compare."
    return CriterionResult("MG-5b", Status.INFO, None, "", txt)


def assess_management(c: CompanyData, peers: list[CompanyData], results: list[CriterionResult],
                      sector: Sector, cfg: dict, past_close: tuple[str, float] | None) -> list[CriterionResult]:
    """All MG checks in RULES 5B order. `results` are the C14/C5 results for reuse;
    `past_close` is the Alpaca close for retained_start() (MG-2a), or None."""
    by_id = {r.rule_id: r for r in results}
    roe = mg_roe_vs_peers(c, peers, cfg)
    return [
        *mg_reused_record(by_id), roe, mg_margin_trend(c, sector, cfg),
        mg_retained_earnings(c, cfg, past_close), mg_share_count(c, cfg), mg_impairments(c, cfg),
        mg_dividend_policy(c, by_id, cfg), mg_buyback_timing(c, cfg),
        mg_recurring_charges(c, cfg), mg_cash_vs_profit(c, sector, cfg), mg_debt(by_id),
        *mg_manual(), mg_question_price(by_id), mg_question_peers(roe),
    ]
