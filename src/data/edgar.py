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


def _days(fact: dict) -> int:
    return (date.fromisoformat(fact["end"]) - date.fromisoformat(fact["start"])).days


class EdgarClient:
    def __init__(self, fetch: Fetch, cache: DiskCache, user_agent: str, cfg: dict):
        self.fetch, self.cache, self.user_agent = fetch, cache, user_agent
        self.ttl_days = cfg["ttl_days"]

    def _get(self, url: str) -> dict:
        cached = self.cache.get(url, self.ttl_days)
        if cached is not None:
            return cached
        payload = self.fetch(url, {"User-Agent": self.user_agent})
        self.cache.put(url, payload)
        return payload

    def cik_for(self, ticker: str) -> int | None:
        """Look up a CIK from SEC company_tickers.json, case-insensitive."""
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
        units = gaap.get(tag, {}).get("units", {})
        return next(iter(units.values()), []) if units else []

    def _annual(self, gaap: dict, tag: str) -> dict[int, float]:
        """Annual duration facts from 10-K filings; the latest `filed` wins per fiscal year."""
        best: dict[int, dict] = {}
        for f in self._facts(gaap, tag):
            if (f.get("form", "").startswith("10-K") and f.get("fp") == "FY" and "start" in f
                    and ANNUAL_DAYS[0] <= _days(f) <= ANNUAL_DAYS[1]):
                fy = int(f["end"][:4])
                if fy not in best or f["filed"] > best[fy]["filed"]:
                    best[fy] = f
        return {fy: f["val"] for fy, f in best.items()}

    def _instant(self, gaap: dict, tag: str) -> float | None:
        """Balance-sheet value at the max `end` across 10-K/10-Q; ties go to the latest `filed`."""
        cands = [f for f in self._facts(gaap, tag) if f.get("form") in ("10-K", "10-Q")]
        if not cands:
            return None
        return max(cands, key=lambda f: (f["end"], f["filed"]))["val"]

    def _first_instant(self, gaap: dict, tags: list[str]) -> float | None:
        for t in tags:
            v = self._instant(gaap, t)
            if v is not None:
                return v
        return None

    def _eps_ttm(self, gaap: dict, eps: dict[int, float], latest: int | None, notes: list[str]) -> float | None:
        if latest is None:
            return None
        facts = self._facts(gaap, "EarningsPerShareDiluted")
        qs = [f for f in facts if f.get("fy") == latest + 1 and f.get("form", "").startswith("10-Q") and "start" in f]
        if not qs:
            notes.append("eps_ttm = FY EPS (no later 10-Q YTD)")
            return eps[latest]
        cur = max(qs, key=lambda f: (f["end"], f["filed"]))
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

        eps = self._annual(gaap, "EarningsPerShareDiluted")
        cont = self._annual(gaap, "IncomeLossFromContinuingOperationsPerDilutedShare")
        latest = max(eps) if eps else None
        for year in sorted(eps):
            if year not in cont:
                notes.append(f"EPS fallback used for {year} (D-7)")

        revenue = None
        for tag in REVENUE_TAGS:
            annual = self._annual(gaap, tag)
            if latest in annual:
                revenue = annual[latest]
                break

        ltd = self._instant(gaap, "LongTermDebtNoncurrent")
        if ltd is None:
            total, current = self._instant(gaap, "LongTermDebt"), self._instant(gaap, "LongTermDebtCurrent")
            if total is not None and current is not None:
                ltd = total - current

        leases = [v for v in (self._instant(gaap, t) for t in LEASE_TAGS) if v is not None]

        shares = None
        share_facts = self._facts(dei, "EntityCommonStockSharesOutstanding")
        if share_facts:
            end = max(f["end"] for f in share_facts)
            shares = sum(f["val"] for f in share_facts if f["end"] == end)

        return dict(
            eps_diluted=eps, eps_cont_ops_diluted=cont, eps_ttm=self._eps_ttm(gaap, eps, latest, notes),
            revenue=revenue,
            current_assets=self._instant(gaap, "AssetsCurrent"),
            current_liabilities=self._instant(gaap, "LiabilitiesCurrent"),
            long_term_debt=ltd,
            current_portion_ltd=self._instant(gaap, "LongTermDebtCurrent"),
            short_term_borrowings=self._first_instant(gaap, ["ShortTermBorrowings", "CommercialPaper"]),
            lease_liabilities=sum(leases) if leases else None,
            equity=self._instant(gaap, "StockholdersEquity"),
            goodwill=self._instant(gaap, "Goodwill"),
            intangibles=self._instant(gaap, "IntangibleAssetsNetExcludingGoodwill"),
            shares_outstanding=shares, latest_fiscal_year=latest, notes=notes,
        )
