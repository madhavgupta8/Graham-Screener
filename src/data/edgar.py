"""SEC EDGAR client: ticker -> CIK, SIC/name, and annual/instant fundamentals from XBRL companyfacts."""
from datetime import date

from src.data.cache import DiskCache
from src.data.http import Fetch

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

REVENUE_TAGS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"]
LEASE_TAGS = ["OperatingLeaseLiabilityNoncurrent", "OperatingLeaseLiabilityCurrent",
              "FinanceLeaseLiabilityNoncurrent", "FinanceLeaseLiabilityCurrent"]
ANNUAL_DAYS = (350, 380)
# 52/53-week calendars: a fiscal year ending on or before this day of January (e.g. 2012-01-01)
# belongs to the previous calendar year, so it does not collide with the next year's period.
LATE_YEAR_END_CUTOFF = (1, 7)  # (month, day)
# D-8 NCAV inputs. Total liabilities: Liabilities, else LiabilitiesAndStockholdersEquity minus equity.
LIABILITIES_TAG = "Liabilities"
LIAB_AND_EQUITY_TAG = "LiabilitiesAndStockholdersEquity"
PREFERRED_TAGS = ["PreferredStockValue", "PreferredStockValueOutstanding"]
EQUITY_TAGS = ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
# XBRL unit expected per tag kind (data-format parameter, not a book threshold)
EPS_TAGS = {"EarningsPerShareDiluted", "IncomeLossFromContinuingOperationsPerDilutedShare"}
SHARES_TAGS = {"EntityCommonStockSharesOutstanding", "WeightedAverageNumberOfDilutedSharesOutstanding"}
# MG-* history series (RULES 5B): series -> XBRL tags, first tag with a value wins per fiscal year
HISTORY_TAGS = {
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "operating_income": ["OperatingIncomeLoss"],
    "revenue": REVENUE_TAGS,
    "cfo": ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "diluted_shares": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
    "goodwill_impairment": ["GoodwillImpairmentLoss"],
    "restructuring": ["RestructuringCharges"],
    "dividends_paid": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"],
    "buybacks": ["PaymentsForRepurchaseOfCommonStock"],
}
EPS_UNIT, SHARES_UNIT, MONEY_UNIT = "USD/shares", "shares", "USD"


def _days(fact: dict) -> int:
    return (date.fromisoformat(fact["end"]) - date.fromisoformat(fact["start"])).days


def _fiscal_year(end: str) -> int:
    """Fiscal year of a 10-K period ending `end` (ISO date); early-January ends map to the prior year."""
    d = date.fromisoformat(end)
    return d.year - 1 if (d.month, d.day) <= LATE_YEAR_END_CUTOFF else d.year


class EdgarClient:
    def __init__(self, fetch: Fetch, cache: DiskCache, user_agent: str, cfg: dict):
        self.fetch, self.cache, self.user_agent = fetch, cache, user_agent
        self.ttl_days = cfg["ttl_days"]
        self.cik_overrides = {k.upper(): int(v) for k, v in (cfg.get("cik_overrides") or {}).items()}

    def _get(self, url: str) -> dict:
        cached = self.cache.get(url, self.ttl_days)
        if cached is not None:
            return cached
        payload = self.fetch(url, {"User-Agent": self.user_agent})
        self.cache.put(url, payload)
        return payload

    def cik_for(self, ticker: str) -> int | None:
        """Config override first, else SEC company_tickers.json; case-insensitive."""
        if ticker.upper() in self.cik_overrides:
            return self.cik_overrides[ticker.upper()]
        for row in self._get(TICKERS_URL).values():
            if row["ticker"].upper() == ticker.upper():
                return int(row["cik_str"])
        return None

    def sic_and_name(self, cik: int) -> tuple[int | None, str]:
        data = self._get(SUBMISSIONS_URL.format(cik=cik))
        sic = data.get("sic")
        return (int(sic) if sic else None), data.get("name", "")

    # --- companyfacts helpers -------------------------------------------------
    @staticmethod
    def _facts(gaap: dict, tag: str) -> list[dict]:
        """Facts under the tag's expected unit; if that unit is absent, the merge of all units."""
        units = gaap.get(tag, {}).get("units", {})
        want = EPS_UNIT if tag in EPS_TAGS else SHARES_UNIT if tag in SHARES_TAGS else MONEY_UNIT
        if want in units:
            return units[want]
        return [f for facts in units.values() for f in facts]

    def _annual_facts(self, gaap: dict, tag: str) -> dict[int, dict]:
        """Annual duration facts from 10-K filings (D-1, D-7); the latest `filed` wins per fiscal year."""
        best: dict[int, dict] = {}
        for f in self._facts(gaap, tag):
            if (f.get("form", "").startswith("10-K") and f.get("fp") == "FY" and "start" in f
                    and ANNUAL_DAYS[0] <= _days(f) <= ANNUAL_DAYS[1]):
                fy = _fiscal_year(f["end"])
                if fy not in best or f["filed"] > best[fy]["filed"]:
                    best[fy] = f
        return best

    def _annual(self, gaap: dict, tag: str) -> dict[int, float]:
        """Fiscal year -> value of the annual facts (D-1 EPS history, D-7 continuing-ops EPS)."""
        return {fy: f["val"] for fy, f in self._annual_facts(gaap, tag).items()}

    def _latest(self, gaap: dict, tag: str, floor: str, forms=("10-K", "10-Q")) -> dict | None:
        """Latest balance-sheet fact: max `end` across 10-K/10-Q, ties to the latest `filed`.

        Staleness ruling: a tag counts as present only if its latest `end` is at or after `floor`
        (the latest fiscal-year `end`), so a tag last reported years ago never beats a current one.
        """
        cands = [f for f in self._facts(gaap, tag) if f.get("form") in forms]
        if not cands:
            return None
        best = max(cands, key=lambda f: (f["end"], f["filed"]))
        return best if best["end"] >= floor else None

    def _instant(self, gaap: dict, tag: str, floor: str) -> float | None:
        f = self._latest(gaap, tag, floor)
        return None if f is None else f["val"]

    def _first_instant(self, gaap: dict, tags: list[str], floor: str) -> float | None:
        for t in tags:
            v = self._instant(gaap, t, floor)
            if v is not None:
                return v
        return None

    def _long_term_debt(self, gaap: dict, floor: str) -> float | None:
        """LongTermDebtNoncurrent, else LongTermDebt - LongTermDebtCurrent taken at one common `end`."""
        v = self._instant(gaap, "LongTermDebtNoncurrent", floor)
        if v is not None:
            return v
        def by_end(tag):
            out: dict[str, dict] = {}
            for f in self._facts(gaap, tag):
                if f.get("form") in ("10-K", "10-Q") and (f["end"] not in out or f["filed"] > out[f["end"]]["filed"]):
                    out[f["end"]] = f
            return out
        total, current = by_end("LongTermDebt"), by_end("LongTermDebtCurrent")
        common = [e for e in total if e in current and e >= floor]
        if not common:
            return None
        end = max(common)
        return total[end]["val"] - current[end]["val"]

    def _total_liabilities(self, gaap: dict, floor: str, notes: list[str]) -> float | None:
        """D-8, p. 391: total liabilities. `Liabilities`, else LiabilitiesAndStockholdersEquity minus
        equity including noncontrolling interest (else minus parent equity, with a note)."""
        v = self._instant(gaap, LIABILITIES_TAG, floor)
        if v is not None:
            return v
        total = self._instant(gaap, LIAB_AND_EQUITY_TAG, floor)
        if total is None:
            return None
        eq = self._instant(gaap, EQUITY_TAGS[1], floor)
        if eq is not None:
            notes.append("total liabilities = liabilities and equity - equity incl. noncontrolling interest (D-8)")
            return total - eq
        eq = self._instant(gaap, EQUITY_TAGS[0], floor)
        if eq is None:
            return None
        notes.append("total liabilities = liabilities and equity - equity; includes noncontrolling interest (D-8)")
        return total - eq

    def _preferred(self, gaap: dict, floor: str, notes: list[str]) -> float | None:
        """D-8, p. 391, Decision Q24: preferred stock from the filing history.

        Current fact -> its value. Never reported -> 0 (no preferred stock issued). Last report was 0
        -> 0. Last report above 0 but not current -> None (not available).
        """
        v = self._first_instant(gaap, PREFERRED_TAGS, floor)
        if v is not None:
            return v
        hist = [f for t in PREFERRED_TAGS for f in self._facts(gaap, t) if f.get("form") in ("10-K", "10-Q")]
        if not hist:
            notes.append("preferred stock never reported: taken as 0 (D-8, Decision Q24)")
            return 0.0
        last = max(hist, key=lambda f: (f["end"], f["filed"]))
        if last["val"] == 0:
            notes.append(f"preferred stock last reported as 0 at {last['end']}: taken as 0 (D-8, Decision Q24)")
            return 0.0
        notes.append(f"preferred stock last reported at {last['end']} and not since: not available (D-8, Decision Q24)")
        return None

    def _shares(self, dei: dict) -> float | None:
        """Sum all classes at the latest `end`, using only the latest-`filed` accession (no amendment double count)."""
        facts = self._facts(dei, "EntityCommonStockSharesOutstanding")
        if not facts:
            return None
        end = max(f["end"] for f in facts)
        at_end = [f for f in facts if f["end"] == end]
        latest = max(at_end, key=lambda f: (f["filed"], f.get("accn", "")))
        return sum(f["val"] for f in at_end if f.get("accn") == latest.get("accn"))

    def _annual_merged(self, gaap: dict, tags: list[str]) -> dict[int, float]:
        """MG-* (RULES 5B): fiscal year -> value from the first tag in `tags` that reports that year."""
        out: dict[int, float] = {}
        for tag in tags:
            for fy, v in self._annual(gaap, tag).items():
                out.setdefault(fy, v)
        return out

    def _equity_by_year(self, gaap: dict, fy_ends: dict[int, str]) -> dict[int, float]:
        """MG-1d (RULES 5B): year-end equity (D-5 tags) at each fiscal year's `end`, latest 10-K filing wins."""
        out: dict[int, float] = {}
        for tag in EQUITY_TAGS:
            best: dict[str, dict] = {}
            for f in self._facts(gaap, tag):
                if f.get("form", "").startswith("10-K") and "start" not in f and (
                        f["end"] not in best or f["filed"] > best[f["end"]]["filed"]):
                    best[f["end"]] = f
            for fy, end in fy_ends.items():
                if fy not in out and end in best:
                    out[fy] = best[end]["val"]
        return out

    def _cover_shares(self, dei: dict) -> dict[str, float]:
        """MG-2a (RULES 5B): cover-page share count by date; all classes summed within the latest accession."""
        by_end: dict[str, list[dict]] = {}
        for f in self._facts(dei, "EntityCommonStockSharesOutstanding"):
            by_end.setdefault(f["end"], []).append(f)
        out = {}
        for end, fs in by_end.items():
            latest = max(fs, key=lambda f: (f["filed"], f.get("accn", "")))
            out[end] = sum(f["val"] for f in fs if f.get("accn") == latest.get("accn"))
        return out

    def _eps_ttm(self, gaap: dict, eps: dict[int, float], latest: int | None, notes: list[str]) -> float | None:
        if latest is None:
            return None
        facts = self._facts(gaap, "EarningsPerShareDiluted")
        qs = [f for f in facts if f.get("fy") == latest + 1 and f.get("form", "").startswith("10-Q") and "start" in f]
        if not qs:
            notes.append("eps_ttm = FY EPS (no later 10-Q YTD)")
            return eps[latest]
        cur = max(qs, key=lambda f: (f["end"], _days(f), f["filed"]))  # YTD = longest span at the latest end
        prior_key = (f"{int(cur['start'][:4]) - 1}{cur['start'][4:]}", f"{int(cur['end'][:4]) - 1}{cur['end'][4:]}")
        priors = [f for f in facts if (f.get("start"), f.get("end")) == prior_key
                  and f.get("form", "").startswith("10-")]
        if not priors:
            notes.append("eps_ttm = FY EPS (no prior-year YTD comparison)")
            return eps[latest]
        prior = max(priors, key=lambda f: f["filed"])
        notes.append(f"eps_ttm = FY EPS + YTD to {cur['end']} - prior-year YTD (TTM)")
        return eps[latest] + cur["val"] - prior["val"]

    def company_fields(self, cik: int) -> dict:
        """Return CompanyData keyword fields from XBRL companyfacts."""
        facts = self._get(FACTS_URL.format(cik=cik)).get("facts", {})
        gaap, dei = facts.get("us-gaap", {}), facts.get("dei", {})
        notes: list[str] = []

        eps_facts = self._annual_facts(gaap, "EarningsPerShareDiluted")
        eps = {fy: f["val"] for fy, f in eps_facts.items()}
        cont = self._annual(gaap, "IncomeLossFromContinuingOperationsPerDilutedShare")
        latest = max(eps) if eps else None
        floor = eps_facts[latest]["end"] if latest is not None else ""
        if not eps:
            notes.append("no annual diluted EPS facts found in EDGAR")
        for year in sorted(eps):
            if year not in cont:
                notes.append(f"EPS fallback used for {year} (D-7)")

        revenue = None
        for tag in REVENUE_TAGS:
            annual = self._annual(gaap, tag)
            if latest in annual:
                revenue = annual[latest]
                break

        leases = [v for v in (self._instant(gaap, t, floor) for t in LEASE_TAGS) if v is not None]

        equity = self._instant(gaap, EQUITY_TAGS[0], floor)
        if equity is None:
            equity = self._instant(gaap, EQUITY_TAGS[1], floor)
            if equity is not None:
                notes.append("equity includes noncontrolling interest (fallback tag, D-5)")

        fy_ends = {fy: f["end"] for fy, f in eps_facts.items()}
        history = {k: self._annual_merged(gaap, tags) for k, tags in HISTORY_TAGS.items()}
        history["equity"] = self._equity_by_year(gaap, fy_ends)

        return dict(
            eps_diluted=eps, eps_cont_ops_diluted=cont, eps_ttm=self._eps_ttm(gaap, eps, latest, notes),
            revenue=revenue,
            current_assets=self._instant(gaap, "AssetsCurrent", floor),
            current_liabilities=self._instant(gaap, "LiabilitiesCurrent", floor),
            long_term_debt=self._long_term_debt(gaap, floor),
            current_portion_ltd=self._instant(gaap, "LongTermDebtCurrent", floor),
            short_term_borrowings=self._first_instant(gaap, ["ShortTermBorrowings", "CommercialPaper"], floor),
            lease_liabilities=sum(leases) if leases else None,
            equity=equity,
            goodwill=self._instant(gaap, "Goodwill", floor),
            intangibles=self._instant(gaap, "IntangibleAssetsNetExcludingGoodwill", floor),
            total_liabilities=self._total_liabilities(gaap, floor, notes),
            preferred_stock=self._preferred(gaap, floor, notes),
            shares_outstanding=self._shares(dei), latest_fiscal_year=latest, notes=notes,
            cik=cik, history=history, fy_ends=fy_ends, cover_shares=self._cover_shares(dei),
        )
