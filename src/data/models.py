"""Data model shared by the fetchers, metrics and criteria."""
from dataclasses import dataclass, field
from datetime import date


@dataclass
class CompanyData:
    ticker: str
    name: str = ""
    sic: int | None = None
    price: float | None = None
    shares_outstanding: float | None = None
    eps_diluted: dict[int, float] = field(default_factory=dict)          # fiscal year -> EPS
    eps_cont_ops_diluted: dict[int, float] = field(default_factory=dict) # fiscal year -> EPS (D-7)
    eps_ttm: float | None = None
    dividends_by_year: dict[int, float] = field(default_factory=dict)    # calendar year -> $/share
    dividend_coverage_start: int | None = None                           # first year the source covers
    revenue: float | None = None
    current_assets: float | None = None
    current_liabilities: float | None = None
    long_term_debt: float | None = None          # noncurrent
    current_portion_ltd: float | None = None
    short_term_borrowings: float | None = None
    lease_liabilities: float | None = None
    equity: float | None = None
    goodwill: float | None = None
    intangibles: float | None = None
    total_liabilities: float | None = None       # D-8 NCAV: all liabilities (prior claims)
    preferred_stock: float | None = None         # D-8 NCAV: preferred stock (prior claim)
    latest_fiscal_year: int | None = None
    cik: int | None = None
    history: dict[str, dict[int, float]] = field(default_factory=dict)  # MG-*: series -> fiscal year -> value
    fy_ends: dict[int, str] = field(default_factory=dict)               # fiscal year -> period end (ISO)
    cover_shares: dict[str, float] = field(default_factory=dict)        # MG-2a: cover-page date -> shares
    notes: list[str] = field(default_factory=list)   # data-quality notes, e.g. "EPS fallback used for 2019"


@dataclass(frozen=True)
class MarketInputs:
    as_of: date
    cape: float | None
    sp500_earnings_yield: float | None   # 3-yr avg earnings / latest price (M-2)
    sp500_dividend_yield: float | None
    aaa_yield: float | None              # decimal, e.g. 0.0603
    sources: dict[str, str] = field(default_factory=dict)   # input name -> "source, as-of date"
