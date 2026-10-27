# Graham Defensive Screener Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a minimal Python tool that screens stocks against Graham's defensive-investor rules, assesses the market level, and outputs a stock/bond allocation plus a monthly DCA schedule, all as CSV, with every threshold traceable to `RULES.md`.

**Architecture:**
- **Pure logic modules:** `screener`, `market_level`, `allocation`, `dca`. These operate on plain dataclasses and a loaded config. They have no I/O, so every rule can be tested with a hand-made fixture.
- **Thin data layer:** `src/data/` fetches from SEC EDGAR, Alpaca (market data only), Alpha Vantage, FRED, and Shiller. Results go through one disk cache. Each client takes an injectable `fetch` callable so tests never touch the network.
- **CLI:** `src/cli.py` wires the pieces together and writes to `outputs/`.

**Tech Stack:** Python ≥ 3.11 (run via `uv` with 3.12), `requests`, `PyYAML`, `python-dotenv`, `xlrd` (Shiller `.xls`), `pytest`.

**Spec:** `init.md` (task spec) and `RULES.md` (all rules, thresholds, citations, decisions). Executors must read both. Every rule ID used below (C14-1, M-4, DCA-5, …) is defined in `RULES.md`.

## Global Constraints

- Source of truth is `refs/` (Fourth Revised Edition + Zweig commentary) as recorded in `RULES.md`. Implement nothing that is not in `RULES.md`. Add no features beyond the book.
- **No magic numbers:** every threshold comes from `config.yaml`. Code contains no rule constants.
- Every criterion function returns a `CriterionResult` with status, value, threshold and note, so the output shows *why* a stock passed or failed.
- **No trading or broker integration.** Alpaca is used **only** through `https://data.alpaca.markets/v2/stocks/snapshots`. Never call `ALPACA_ENDPOINT` (`paper-api.alpaca.markets`) or any `/v2/orders`, `/v2/positions` or `/v2/account` route.
- **Secrets:**
  - Read keys from `.env` via `python-dotenv`. Keys: `ALPACA_KEY`, `ALPACA_SECRET`, `ALPHA_VANTAGE_KEY`, `FRED_API_KEY`, plus a new `SEC_USER_AGENT`.
  - Keys must never appear in cache filenames, cache contents, logs, exceptions or CSVs.
  - `.env` is git-ignored.
- **Tests:** tests never use the network. There is one test per rule ID, using a hand-made fixture.
- **Outputs:** CSV files in `outputs/`.
- **Portfolio size:** `portfolio.size` in config, default `50000`.
- Python `requires-python = ">=3.11"`. System `python3` is 3.10, so always run through `uv run`.
- Small commits: one per task minimum. Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **Shiller decimal dates.** `2025.1` means **October** 2025, not January (`2025.01`). Parse from the cell's text/number with 2-digit month rounding: `month = round((x - int(x)) * 100)`. Pinned in Task 7.
2. **Non-positive denominators.** A company with average EPS ≤ 0, equity ≤ 0, or a growth base average ≤ 0 must get `FAIL` with a note, not a crash and not a false `PASS` from a negative P/E. Pinned in Tasks 3–4.
3. **API throttle/error bodies.** Alpha Vantage returns HTTP 200 with `{"Information": ...}` or `{"Note": ...}` when over quota. FRED uses `"."` for missing values. These must **not** be cached as data, and must yield `INSUFFICIENT_DATA` with an explanatory note. Pinned in Task 7.
4. **Secret leakage.** The cache key/filename must be computed from the URL with `apikey`/`api_key` query params removed and without headers. Pinned in Task 6.
5. **Short or messy EDGAR histories.** For a recent IPO (fewer than N fiscal years), the rule returns `INSUFFICIENT_DATA`, not `FAIL`. When `10-K` and `10-K/A` duplicate a fiscal year, the latest `filed` wins. Pinned in Task 6.

---

## File Structure

```
(project root — this folder; user renames it to graham-screener/ after the session)
├── CLAUDE.md            # project rules for agents (Task 1)
├── RULES.md             # exists
├── README.md            # Task 1 stub, Task 11 final
├── config.yaml          # all thresholds (Task 1)
├── pyproject.toml       # uv project (Task 1)
├── universe.txt         # tickers to screen, one per line (Task 1)
├── .gitignore           # Task 1
├── refs/                # book (exists, read-only, git-ignored PDF)
├── plans/               # this plan
├── src/
│   ├── __init__.py
│   ├── config.py        # load_config()
│   ├── results.py       # Status, CriterionResult, check_max/check_min/check_count, overall_status
│   ├── metrics.py       # pure calculations on CompanyData
│   ├── sectors.py       # classify_sector()
│   ├── screener.py      # all C14/C5/C8 criteria + screen_company/screen_universe + portfolio checks
│   ├── market_level.py  # assess_market()
│   ├── allocation.py    # target_stock_pct, rebalance
│   ├── dca.py           # build_schedule()
│   ├── cli.py           # `screen`, `market`, `plan` commands
│   └── data/
│       ├── __init__.py
│       ├── models.py    # CompanyData, MarketInputs dataclasses
│       ├── cache.py     # DiskCache, redact_url()
│       ├── http.py      # make_fetch() with rate limiting
│       ├── edgar.py     # ticker→CIK, companyfacts→CompanyData fields, SIC
│       ├── alphavantage.py  # dividends by year, daily budget
│       ├── alpaca.py    # latest prices (market data only)
│       ├── fred.py      # Moody's Aaa
│       ├── shiller.py   # CAPE, S&P 500 P/E/D from ie_data.xls
│       └── loader.py    # assemble CompanyData + MarketInputs from clients
├── tests/
│   ├── conftest.py      # cfg fixture, make_company() factory
│   ├── fixtures/        # hand-made JSON / row fixtures
│   └── test_*.py
└── outputs/.gitkeep
```

---

### Task 1: Project scaffold, config, CLAUDE.md

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `config.yaml`, `universe.txt`, `CLAUDE.md`, `README.md`, `src/__init__.py`, `src/config.py`, `src/data/__init__.py`, `outputs/.gitkeep`, `tests/conftest.py`, `tests/test_config.py`

**Interfaces:**
- Produces: `load_config(path: str | Path = "config.yaml") -> dict` (plain nested dict). Fixture `cfg` in `tests/conftest.py` returns `load_config()`.

- [ ] **Step 1: Init repo and uv project**

```bash
git init
uv init --bare --python 3.12 --name graham-screener
uv add requests pyyaml python-dotenv xlrd
uv add --dev pytest
```

In `pyproject.toml`:
- Set `requires-python = ">=3.11"`.
- Add `[tool.pytest.ini_options] pythonpath = ["."]` and `testpaths = ["tests"]`.

- [ ] **Step 2: `.gitignore`**

```
.env
.cache/
__pycache__/
.venv/
.pytest_cache/
outputs/*.csv
refs/*.pdf
```

The PDF is copyrighted. It stays local and out of git.

- [ ] **Step 3: `config.yaml`** (exact values from `RULES.md`; comments cite rule IDs)

```yaml
portfolio: {size: 50000, target_issues: 25, warn_below: 20, warn_above: 30}          # P-1
screen: {near_miss_tolerance: 0.10, universe_file: universe.txt}                     # Q11
sectors:                                                                              # Q12, SIC ranges inclusive
  railroad: [[4011, 4011], [4013, 4013]]
  utility: [[4911, 4949], [4961, 4961], [4971, 4971], [4991, 4991]]
  financial: [[6000, 6799]]
ch14:
  min_market_cap: 2000000000        # C14-1
  min_current_ratio: 2.0            # C14-2a
  max_ltdebt_to_ncav: 1.0           # C14-2b
  max_debt_to_equity_utility: 2.0   # C14-2c
  stability_years: 10               # C14-3
  dividend_years: 20                # C14-4
  min_growth: 0.3333                # C14-5
  growth_avg_years: 3
  growth_span_years: 10
  max_pe_avg3: 15                   # C14-6
  max_pb: 1.5                       # C14-7
  max_pe_x_pb: 22.5                 # C14-7
ch5:
  min_market_cap: 10000000000       # C5-2a
  prominence_quantile: 0.333        # C5-2b
  min_peers: 3                      # C5-2b: fewer peers in universe -> INSUFFICIENT_DATA
  min_equity_to_cap: {industrial: 0.50, utility: 0.30}   # C5-2c
  dividend_years: 20                # C5-3
  avg_years: 7                      # C5-4a
  max_pe_avg7: 25                   # C5-4a
  max_pe_ttm: 20                    # C5-4b
ch8: {max_p_tbv: 1.333}             # C8-1 (informational)
debt: {include_current_portion: true, include_short_term_borrowings: true, include_lease_liabilities: true}  # D-6
allocation:
  min_stock: 0.25                   # A-1
  max_stock: 0.75                   # A-1
  default_stock: 0.50               # A-2
  rebalance_dates: ["01-01", "07-04"]   # A-3 (Zweig)
investor: {confident_above_50: false, disquieted: false}   # A-4, M-6
market:
  cape_high: 20                     # 4C
  cape_low: 10                      # 4C
  require_ey_below_bond_for_high: true
  high_max_stock: 0.50              # M-4
  disquieted_stock: 0.25            # M-6
  div_to_bond_buy_ratio: 0.6667     # M-3 (informational)
  earnings_avg_years: 3             # M-2
  overrides: {}                     # optional manual inputs: cape, sp500_earnings_yield, sp500_dividend_yield, aaa_yield
dca:
  amount: 1000                      # user-set; the book gives no amount
  period: monthly                   # Q16
  horizon_years: 20                 # DCA-2
  plan_is_new: true                 # DCA-5
  on_high_market: continue          # DCA-4: continue | suspend
  start_date: null                  # null = first day of next month
data:
  cache_dir: .cache
  edgar: {ttl_days: 7, max_requests_per_sec: 10}
  alphavantage: {ttl_days: 90, daily_limit: 25, dividend_coverage_start: 1999, min_interval_s: 15}   # space calls; possible per-minute cap on free keys
  alpaca: {base_url: "https://data.alpaca.markets", feed: iex, batch_size: 100}
  fred: {series_id: AAA, ttl_days: 1}
  shiller: {page_url: "https://shillerdata.com/", ttl_days: 7}
```

- [ ] **Step 4: `universe.txt`**

Start with one ticker per line: `KO`, `MSFT`, `JNJ`, `PG`, `XOM`, `DUK`, `JPM`, `CSX`, `MMM`, `PEP`.

These ten cover industrial, utility, financial and railroad. The user edits this list. Ten names also keep the first Alpha Vantage fill within one day's 25-call quota.

- [ ] **Step 5: `CLAUDE.md`**

Write five short sections:
- **Source of truth:** `RULES.md` and `refs/` only. Don't guess; list unknowns as Open Questions in `RULES.md`.
- **Cite rule IDs:** every function docstring names the rule ID and page.
- **No magic numbers:** thresholds go in `config.yaml`.
- **No trading:** Alpaca market-data endpoint only.
- **Secrets:** never print or log `.env` values.

`README.md` is a stub: the title plus "see RULES.md".

- [ ] **Step 6: Write failing test `tests/test_config.py`**

```python
def test_config_has_rules_values(cfg):
    assert cfg["ch14"]["max_pe_avg3"] == 15
    assert cfg["ch14"]["max_pe_x_pb"] == 22.5
    assert cfg["allocation"]["min_stock"] == 0.25 and cfg["allocation"]["max_stock"] == 0.75
    assert cfg["portfolio"]["size"] == 50000
    assert cfg["allocation"]["rebalance_dates"] == ["01-01", "07-04"]

def test_load_config_missing_file_raises(tmp_path):
    import pytest
    from src.config import load_config
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "nope.yaml")
```

- [ ] **Step 7: Run `uv run pytest tests/test_config.py -v`.** Expected: FAIL (`src.config` missing).
- [ ] **Step 8: Implement `load_config` with `yaml.safe_load`.**
- [ ] **Step 9: Run `uv run pytest -v`.** Expected: PASS.
- [ ] **Step 10: Ask the user to add `SEC_USER_AGENT = "Name email@example.com"` to `.env`.** SEC requires a contact User-Agent. Don't write it yourself.
- [ ] **Step 11: Commit**

```bash
git add .gitignore pyproject.toml uv.lock config.yaml universe.txt CLAUDE.md README.md RULES.md init.md plans src tests outputs/.gitkeep
git commit -m "chore: scaffold graham-screener with config from RULES.md"
```

---

### Task 2: Result types and threshold comparisons

**Files:**
- Create: `src/results.py`, `tests/test_results.py`

**Interfaces:**
- Produces:
  - `class Status(StrEnum)`: `PASS`, `NEAR_MISS`, `FAIL`, `NA = "N/A"`, `INSUFFICIENT_DATA`.
  - `@dataclass(frozen=True) CriterionResult(rule_id: str, status: Status, value: float | None, threshold: str, note: str = "")`.
  - `check_max(rule_id, value: float | None, limit: float, tol: float, threshold: str, note="") -> CriterionResult`: PASS if value ≤ limit; NEAR_MISS if value ≤ limit × (1 + tol); else FAIL. `value is None` → INSUFFICIENT_DATA.
  - `check_min(rule_id, value, limit, tol, threshold, note="") -> CriterionResult`: PASS if value ≥ limit; NEAR_MISS if value ≥ limit × (1 − tol); else FAIL. `None` → INSUFFICIENT_DATA.
  - `check_count(rule_id, ok: int, required: int, tol: float, threshold: str, note="") -> CriterionResult`: PASS if ok ≥ required; NEAR_MISS if ok ≥ required − floor(required × tol); else FAIL. Value = ok.
  - `na(rule_id, note) -> CriterionResult`, `insufficient(rule_id, threshold, note) -> CriterionResult`, `fail(rule_id, value, threshold, note) -> CriterionResult`.
  - `overall_status(results: list[CriterionResult]) -> Status`: precedence FAIL > INSUFFICIENT_DATA > NEAR_MISS > PASS. N/A is ignored. All N/A → PASS.

- [ ] **Step 1: Failing tests**

```python
def test_check_max_pass_near_fail():
    assert check_max("X", 15.0, 15, 0.10, "≤15").status is Status.PASS
    assert check_max("X", 16.4, 15, 0.10, "≤15").status is Status.NEAR_MISS
    assert check_max("X", 16.6, 15, 0.10, "≤15").status is Status.FAIL
    assert check_max("X", None, 15, 0.10, "≤15").status is Status.INSUFFICIENT_DATA

def test_check_min_near_miss():
    assert check_min("X", 1.85, 2.0, 0.10, "≥2").status is Status.NEAR_MISS
    assert check_min("X", 1.75, 2.0, 0.10, "≥2").status is Status.FAIL

def test_check_count_near_miss_allows_floor_of_tolerance():
    assert check_count("X", 18, 20, 0.10, "20y").status is Status.NEAR_MISS
    assert check_count("X", 17, 20, 0.10, "20y").status is Status.FAIL
    assert check_count("X", 9, 10, 0.10, "10y").status is Status.NEAR_MISS

def test_overall_precedence():
    r = lambda s: CriterionResult("X", s, None, "")
    assert overall_status([r(Status.PASS), r(Status.NA)]) is Status.PASS
    assert overall_status([r(Status.NEAR_MISS), r(Status.INSUFFICIENT_DATA)]) is Status.INSUFFICIENT_DATA
    assert overall_status([r(Status.FAIL), r(Status.INSUFFICIENT_DATA)]) is Status.FAIL
```

- [ ] **Step 2: Run `uv run pytest tests/test_results.py -v`.** Expected: FAIL (import error).
- [ ] **Step 3: Implement `src/results.py`** per the Interfaces block.
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: add criterion result types and near-miss comparisons`.

---

### Task 3: Data model, sectors and metrics

**Files:**
- Create: `src/data/models.py`, `src/sectors.py`, `src/metrics.py`, `tests/test_metrics.py`, `tests/test_sectors.py`; extend `tests/conftest.py`

**Interfaces:**
- Produces, in `src/data/models.py`:

```python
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
    latest_fiscal_year: int | None = None
    notes: list[str] = field(default_factory=list)   # data-quality notes, e.g. "EPS fallback used for 2019"

@dataclass(frozen=True)
class MarketInputs:
    as_of: date
    cape: float | None
    sp500_earnings_yield: float | None   # 3-yr avg earnings / latest price (M-2)
    sp500_dividend_yield: float | None
    aaa_yield: float | None              # decimal, e.g. 0.0603
    sources: dict[str, str] = field(default_factory=dict)   # input name -> "source, as-of date"
```

- Produces, in `src/sectors.py`: `class Sector(StrEnum): INDUSTRIAL, UTILITY, FINANCIAL`. `classify_sector(sic: int | None, cfg: dict) -> Sector`. Railroad SICs map to `INDUSTRIAL` (Q12b). `None` maps to `INDUSTRIAL`. `is_railroad(sic, cfg) -> bool` is used only for the p. 362 note.
- Produces, in `src/metrics.py` (each returns `None` when inputs are missing; never raises on ≤ 0):
  - `avg_eps(eps: dict[int, float], end_year: int, n: int) -> float | None`: mean of years end_year−n+1..end_year. `None` if any year is missing.
  - `market_cap(c) -> float | None`.
  - `total_debt(c, cfg) -> float | None`: long_term_debt plus the D-6 components enabled in config. Missing components count as 0. `None` only if all of them are missing.
  - `working_capital(c) -> float | None`.
  - `pe(price: float | None, eps: float | None) -> float | None`: `None` if eps ≤ 0.
  - `pb(c) -> float | None`: market_cap / equity. `None` if equity ≤ 0.
  - `p_tbv(c) -> float | None`: market_cap / (equity − goodwill − intangibles). `None` if the denominator ≤ 0.
  - `eps_growth(c, cfg) -> float | None`: per C14-5 using `eps_for_growth`. `None` if the base average ≤ 0 or any year is missing.
  - `eps_for_growth(c) -> dict[int, float]`: continuing-ops EPS where present, else diluted EPS (D-7).
  - `stability_index(eps: dict[int, float], end_year: int) -> float | None`: D-4. 1.0 = no decline.
  - `earnings_yield_avg3(c) -> float | None`: avg 3-yr diluted EPS / price.

- [ ] **Step 1: Failing tests.** Use a `make_company(**overrides)` factory in conftest. Its defaults are a healthy industrial:
  - price 50, shares 1e9
  - EPS 2.0 in every year 2011–2025
  - equity 40e9
  - current assets 30e9, current liabilities 10e9
  - long-term debt 5e9
  - dividends 1.0 in every year 2000–2025
  - sic 2080

```python
def test_avg_eps_requires_every_year():
    assert avg_eps({2023: 1, 2024: 2, 2025: 3}, 2025, 3) == 2
    assert avg_eps({2023: 1, 2025: 3}, 2025, 3) is None

def test_pe_and_pb_none_on_non_positive_denominators():
    assert pe(50, -1.0) is None and pe(50, 0) is None
    assert pb(make_company(equity=-5e9)) is None

def test_total_debt_includes_d6_components(cfg):
    c = make_company(long_term_debt=5e9, current_portion_ltd=1e9, short_term_borrowings=2e9, lease_liabilities=0.5e9)
    assert total_debt(c, cfg) == 8.5e9

def test_eps_growth_uses_cont_ops_with_fallback(cfg):
    eps = {y: 1.0 for y in range(2013, 2026)}; eps.update({2023: 1.5, 2024: 1.5, 2025: 1.5})
    c = make_company(eps_diluted=eps, eps_cont_ops_diluted={2025: 1.8})
    # end avg = (1.5+1.5+1.8)/3 = 1.6 ; base avg 2013-2015 = 1.0
    assert round(eps_growth(c, cfg), 4) == 0.6

def test_eps_growth_none_when_base_non_positive(cfg):
    eps = {y: 1.0 for y in range(2013, 2026)}; eps.update({2013: -1, 2014: -1, 2015: 0})
    assert eps_growth(make_company(eps_diluted=eps), cfg) is None

def test_stability_index_ch13_definition():
    eps = {2013: 2, 2014: 2, 2015: 2, 2016: 1.6}   # 20% drop vs prior-3 avg 2.0
    assert stability_index(eps, 2016) == 0.8

def test_classify_sector(cfg):
    assert classify_sector(4011, cfg) is Sector.INDUSTRIAL   # railroad -> industrial (Q12b)
    assert classify_sector(4911, cfg) is Sector.UTILITY
    assert classify_sector(6021, cfg) is Sector.FINANCIAL
    assert classify_sector(None, cfg) is Sector.INDUSTRIAL
```

  `stability_index` returns min over the window of (EPS_y / avg(EPS_{y−3..y−1})), capped at 1.0. The window is the last 10 years with full prior-3 data; years without that data are skipped.

- [ ] **Step 2: Run `uv run pytest tests/test_metrics.py tests/test_sectors.py -v`.** Expected: FAIL.
- [ ] **Step 3: Implement the three modules** per the Interfaces block.
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: add company data model, sectors and Graham metrics`.

---

### Task 4: Chapter 14 criteria (primary screen)

**Files:**
- Create: `src/screener.py` (part 1), `tests/test_screener_ch14.py`

**Interfaces:**
- Consumes: Tasks 2–3.
- Produces: one function per rule with the signature `crit_xxx(c: CompanyData, sector: Sector, cfg: dict, as_of_year: int) -> CriterionResult`:
  - `crit_size` (C14-1, all sectors except financial → N/A)
  - `crit_current_ratio` (C14-2a, industrial only; utility/financial → N/A)
  - `crit_debt_vs_working_capital` (C14-2b, industrial only). Value = total_debt / working_capital. If working_capital ≤ 0 → FAIL with note.
  - `crit_utility_debt_to_equity` (C14-2c, utility only; else N/A)
  - `crit_earnings_stability` (C14-3). Uses `check_count` over the last `stability_years` FYs ending `c.latest_fiscal_year`; counts years with EPS > 0. If fewer years exist than required → INSUFFICIENT_DATA.
  - `crit_dividend_record` (C14-4). Counts calendar years as_of_year−20..as_of_year−1 with dividends > 0 via `check_count`. If `dividend_coverage_start` is None or > the first required year → INSUFFICIENT_DATA, with the note "dividend source covers from {start}".
  - `crit_earnings_growth` (C14-5). Uses `check_min` on `eps_growth`. If growth is None because the base is ≤ 0 → FAIL, note "base-period average EPS ≤ 0". If years are missing → INSUFFICIENT_DATA.
  - `crit_pe_3yr` (C14-6). Uses `check_max(pe(price, avg3))`. If avg3 ≤ 0 → FAIL, note "3-yr avg EPS ≤ 0".
  - `crit_price_to_book` (C14-7). value = pb.
    - PASS if pb ≤ max_pb OR pe×pb ≤ max_pe_x_pb.
    - Otherwise NEAR_MISS if either is within tolerance.
    - Else FAIL.
    - The note always shows both numbers, e.g. `"P/B=1.80, PExPB=27.0"`.
    - equity ≤ 0 → FAIL.
- Financial sector: only C14-6 and C14-7 are evaluated. Every other C14 function returns `na(rule_id, "not specified for financials (p. 361)")`.
- Threshold strings cite the rule, e.g. `"≤ 15× avg EPS 3y (C14-6, p. 349)"`.

- [ ] **Step 1: Failing tests.** One per rule, plus sector cases.

```python
def test_c14_1_size(cfg):            # $2B (Zweig p.369)
    assert crit_size(make_company(price=1.9, shares_outstanding=1e9), Sector.INDUSTRIAL, cfg, 2026).status is Status.NEAR_MISS
    assert crit_size(make_company(price=1.0, shares_outstanding=1e9), Sector.INDUSTRIAL, cfg, 2026).status is Status.FAIL

def test_c14_2a_current_ratio_and_utility_na(cfg):
    assert crit_current_ratio(make_company(current_assets=19e9, current_liabilities=10e9), Sector.INDUSTRIAL, cfg, 2026).status is Status.NEAR_MISS
    assert crit_current_ratio(make_company(), Sector.UTILITY, cfg, 2026).status is Status.NA

def test_c14_2b_debt_vs_working_capital(cfg):
    assert crit_debt_vs_working_capital(make_company(long_term_debt=25e9), Sector.INDUSTRIAL, cfg, 2026).status is Status.FAIL

def test_c14_2c_utility_debt_to_equity(cfg):
    assert crit_utility_debt_to_equity(make_company(long_term_debt=70e9, equity=40e9), Sector.UTILITY, cfg, 2026).status is Status.PASS
    assert crit_utility_debt_to_equity(make_company(long_term_debt=100e9, equity=40e9), Sector.UTILITY, cfg, 2026).status is Status.FAIL

def test_c14_3_one_deficit_year_is_near_miss_two_fail(cfg): ...
def test_c14_3_short_history_insufficient(cfg): ...          # 6 FYs of EPS only (recent IPO)
def test_c14_4_dividends_20y_and_coverage(cfg): ...          # gap year -> NEAR_MISS; coverage_start=2015 -> INSUFFICIENT_DATA
def test_c14_5_growth_and_negative_base(cfg): ...            # 0.3333 PASS; 0.31 NEAR_MISS; base<=0 FAIL
def test_c14_6_pe_3yr(cfg):
    c = make_company(price=32.0)       # avg EPS 2.0 -> P/E 16
    assert crit_pe_3yr(c, Sector.INDUSTRIAL, cfg, 2026).status is Status.NEAR_MISS
def test_c14_6_negative_avg_eps_fails(cfg): ...
def test_c14_7_pb_or_blended(cfg):
    # P/B 2.5 but P/E 9 -> 22.5 passes via blended rule (p.349 example)
    c = make_company(price=18.0, equity=7.2e9)   # mcap 18e9 / equity 7.2e9 = 2.5 ; 18/2.0 = 9
    assert crit_price_to_book(c, Sector.INDUSTRIAL, cfg, 2026).status is Status.PASS
def test_financials_only_price_tests(cfg):
    c = make_company(sic=6021)
    assert crit_current_ratio(c, Sector.FINANCIAL, cfg, 2026).status is Status.NA
    assert crit_pe_3yr(c, Sector.FINANCIAL, cfg, 2026).status is Status.PASS
```

  Fill in the `...` bodies with fixtures that hit exactly the stated statuses.

- [ ] **Step 2: Run `uv run pytest tests/test_screener_ch14.py -v`.** Expected: FAIL.
- [ ] **Step 3: Implement the C14 functions** in `src/screener.py`, each with a docstring citing the rule ID and page.
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: implement Chapter 14 defensive criteria`.

---

### Task 5: Chapter 5 criteria, C8-1 flag, company/universe screening, portfolio checks

**Files:**
- Modify: `src/screener.py`
- Create: `tests/test_screener_ch5.py`, `tests/test_screener_portfolio.py`

**Interfaces:**
- Consumes: Tasks 2–4.
- Produces:
  - `crit_c5_large`: C5-2a, market cap ≥ `ch5.min_market_cap`.
  - `crit_c5_conservative_financing`: C5-2c. equity / (equity + total_debt) vs `min_equity_to_cap.industrial` or `.utility`.
  - `crit_c5_dividend_record`: C5-3. Same logic as C14-4 with `ch5.dividend_years`.
  - `crit_c5_pe_7yr`: C5-4a.
  - `crit_c5_pe_ttm`: C5-4b. eps_ttm ≤ 0 → FAIL.
  - Each of the above has signature `(c, sector, cfg, as_of_year) -> CriterionResult`. Financials: only C5-4a/4b are evaluated; the rest → N/A.
  - `crit_c5_prominent(c: CompanyData, peers: list[CompanyData], cfg) -> CriterionResult`: C5-2b.
    - Peers are universe companies with the same 2-digit SIC. Rank by `revenue`, descending.
    - value = rank / n_peers.
    - `check_max` against `prominence_quantile`.
    - Fewer than `ch5.min_peers` peers with revenue → INSUFFICIENT_DATA.
    - The note always includes: "Graham: arbitrary guide, not to be insisted upon (p. 123); peers limited to universe".
  - `info_near_tangible_book(c, cfg) -> CriterionResult`: C8-1. `check_max` on p_tbv. Its status never feeds into the overall result.
  - `@dataclass ScreenRow(ticker: str, name: str, sector: Sector, overall: Status, ch5_overall: Status, results: list[CriterionResult], info: list[CriterionResult], stability_index: float | None, notes: list[str])`.
    - `notes` includes the railroad note from p. 362 when `is_railroad`.
    - It also includes `CompanyData.notes`.
  - `screen_company(c, peers, cfg, as_of_year) -> ScreenRow`:
    - `overall` = `overall_status` of the C14 results.
    - `ch5_overall` = `overall_status` of the C5 results.
  - `screen_universe(companies: list[CompanyData], cfg, as_of_year) -> list[ScreenRow]`.
  - `check_diversification(n_pass: int, cfg) -> CriterionResult`: P-1. PASS if warn_below ≤ n ≤ warn_above; FAIL otherwise. The note shows the target of 25.
  - `check_portfolio_earnings_yield(companies: list[CompanyData], aaa_yield: float | None) -> CriterionResult`: C14-P1.
    - value = equal-weight mean of `earnings_yield_avg3` over companies where it is not None.
    - `check_min` against `aaa_yield`, with tolerance 0. Graham's rule has no stated tolerance.
    - aaa None or no companies → INSUFFICIENT_DATA.

- [ ] **Step 1: Failing tests.** Write one test per C5 rule ID, mirroring Task 4's style. Plus:

```python
def test_c5_2b_prominent_top_third_and_note(cfg):
    peers = [make_company(ticker=t, sic=2080, revenue=r) for t, r in [("A", 90e9), ("B", 50e9), ("C", 10e9), ("D", 5e9), ("E", 1e9), ("F", 0.5e9)]]
    assert crit_c5_prominent(peers[1], peers, cfg).status is Status.PASS     # rank 2/6 = 0.333
    r = crit_c5_prominent(peers[3], peers, cfg)
    assert r.status is Status.FAIL and "p. 123" in r.note

def test_c5_2b_too_few_peers(cfg): ...          # 2 peers -> INSUFFICIENT_DATA
def test_c8_1_is_informational_only(cfg):
    row = screen_company(make_company(goodwill=30e9), [], cfg, 2026)
    assert row.info[0].rule_id == "C8-1" and row.overall is Status.PASS
def test_railroad_note(cfg):
    assert any("p. 362" in n for n in screen_company(make_company(sic=4011), [], cfg, 2026).notes)
def test_p1_diversification(cfg):
    assert check_diversification(25, cfg).status is Status.PASS
    assert check_diversification(12, cfg).status is Status.FAIL
def test_c14_p1_portfolio_earnings_yield():
    cs = [make_company(price=20.0), make_company(price=40.0)]   # EY 10% and 5% -> mean 7.5%
    assert check_portfolio_earnings_yield(cs, 0.075).status is Status.PASS
    assert check_portfolio_earnings_yield(cs, 0.08).status is Status.FAIL
```

- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run `uv run pytest -v`.** Expected: all PASS.
- [ ] **Step 5: Commit** `feat: add Chapter 5 secondary screen, C8-1 flag and portfolio checks`.

---

### Task 6: Disk cache, HTTP fetch, SEC EDGAR client

**Files:**
- Create: `src/data/cache.py`, `src/data/http.py`, `src/data/edgar.py`, `tests/test_cache.py`, `tests/test_edgar.py`, `tests/fixtures/edgar_companyfacts_min.json`, `tests/fixtures/edgar_submissions_min.json`, `tests/fixtures/edgar_tickers_min.json`

**Interfaces:**
- Produces:
  - `redact_url(url: str) -> str`: drops the query params `apikey` and `api_key`, then sorts the remaining params.
  - `class DiskCache(root: Path)` with:
    - `get(url: str, ttl_days: float) -> dict | None`
    - `put(url: str, payload: dict) -> None`
    - `get_raw` / `put_raw` (for xls bytes)
    - The filename is `sha256(redact_url(url))`. Expired entries return None.
  - `Fetch = Callable[[str, dict[str, str]], dict]` (url, headers → parsed JSON).
  - `make_fetch(min_interval_s: float = 0.0, timeout: int = 30) -> Fetch`:
    - Uses `requests`.
    - Raises `DataError(redacted message)` on HTTP errors.
    - Never includes headers or the unredacted URL in exceptions.
  - `fetch_bytes(url) -> bytes` for files.
  - `class EdgarClient(fetch: Fetch, cache: DiskCache, user_agent: str, cfg: dict)` with:
    - `cik_for(ticker: str) -> int | None`: from `https://www.sec.gov/files/company_tickers.json`.
    - `sic_and_name(cik: int) -> tuple[int | None, str]`: from `https://data.sec.gov/submissions/CIK{cik:010d}.json` (fields `sic`, `name`).
    - `company_fields(cik: int) -> dict`: returns the `CompanyData` keyword fields from `https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json`.
  - Annual extraction rule (duration facts):
    - Keep facts where `form` starts with `"10-K"`, `fp == "FY"`, and end − start is 350–380 days.
    - fiscal_year = `int(end[:4])`.
    - On duplicates, the latest `filed` wins.
  - Latest-instant rule (balance sheet): the fact with the max `end` across forms `10-K` and `10-Q`; ties are broken by the latest `filed`.
  - Tag map (first tag present wins; `us-gaap` unless noted):

| Field | Tags |
|---|---|
| eps_diluted | `EarningsPerShareDiluted` (USD/shares) |
| eps_cont_ops_diluted | `IncomeLossFromContinuingOperationsPerDilutedShare` |
| revenue (latest FY) | `Revenues`, `RevenueFromContractWithCustomerExcludingAssessedTax`, `SalesRevenueNet` |
| current_assets / current_liabilities | `AssetsCurrent` / `LiabilitiesCurrent` |
| long_term_debt | `LongTermDebtNoncurrent`, else `LongTermDebt` − `LongTermDebtCurrent` |
| current_portion_ltd | `LongTermDebtCurrent` |
| short_term_borrowings | `ShortTermBorrowings`, `CommercialPaper` |
| lease_liabilities | sum of `OperatingLeaseLiabilityNoncurrent`, `OperatingLeaseLiabilityCurrent`, `FinanceLeaseLiabilityNoncurrent`, `FinanceLeaseLiabilityCurrent` (those present) |
| equity | `StockholdersEquity` |
| goodwill / intangibles | `Goodwill` / `IntangibleAssetsNetExcludingGoodwill` |
| shares_outstanding | `dei:EntityCommonStockSharesOutstanding`: sum all values at the latest `end` (multi-class) |

  - eps_ttm:
    - If a 10-Q for fiscal year latest+1 exists with YTD duration facts: eps_ttm = FY EPS + YTD_current − YTD_prior_year_same_period.
    - Else eps_ttm = FY EPS.
  - Requests use the `User-Agent: {SEC_USER_AGENT}` header, at no more than 10 req/s (`min_interval_s=0.11`).
  - Responses are cached with `edgar.ttl_days`.
  - D-7 fallback: when a year in `eps_diluted` lacks a continuing-ops figure, append a note to the returned `notes` list.

- [ ] **Step 1: Write the hand-made fixtures.**
  - `edgar_companyfacts_min.json` contains:
    - `EarningsPerShareDiluted`: 13 annual facts.
    - A duplicate FY2020 from `10-K/A` with a later `filed` and a different value.
    - One quarterly fact.
    - `AssetsCurrent` / `LiabilitiesCurrent` instants from a 10-K and a newer 10-Q.
    - Two-class `EntityCommonStockSharesOutstanding`.
  - The submissions fixture holds `{"sic": "2080", "name": "TEST CO"}`.
  - The tickers fixture maps `TST` → cik 1234.
- [ ] **Step 2: Failing tests**

```python
def test_redact_url_strips_keys():
    u = "https://x.com/q?symbol=KO&apikey=SECRET&function=DIVIDENDS"
    assert "SECRET" not in redact_url(u) and "symbol=KO" in redact_url(u)

def test_cache_filename_has_no_secret(tmp_path):
    c = DiskCache(tmp_path); c.put("https://x.com/q?api_key=SECRET", {"a": 1})
    assert all("SECRET" not in p.name for p in tmp_path.rglob("*"))
    assert all("SECRET" not in p.read_text() for p in tmp_path.rglob("*") if p.is_file())

def test_cache_ttl_expiry(tmp_path, monkeypatch): ...

def test_edgar_annual_eps_amendment_wins(edgar):          # fake fetch serving fixtures
    f = edgar.company_fields(1234)
    assert f["eps_diluted"][2020] == <10-K/A value>
    assert 2025 in f["eps_diluted"] and len(f["eps_diluted"]) == 13

def test_edgar_latest_instant_prefers_newest_10q(edgar): ...
def test_edgar_shares_sum_classes(edgar): ...
def test_edgar_missing_tags_yield_none(edgar): ...        # no Goodwill tag -> goodwill None
def test_edgar_sends_user_agent_and_ticker_lookup(edgar, calls): ...
```

  The `edgar` fixture builds `EdgarClient` with a fake `fetch` that records calls and serves the fixture by URL suffix.

- [ ] **Step 3: Run.** Expected: FAIL.
- [ ] **Step 4: Implement** `cache.py`, `http.py`, `edgar.py`.
- [ ] **Step 5: Run `uv run pytest -v`.** Expected: PASS.
- [ ] **Step 6: Commit** `feat: add disk cache and SEC EDGAR client`.

---

### Task 7: Alpha Vantage, Alpaca, FRED and Shiller clients

**Files:**
- Create: `src/data/alphavantage.py`, `src/data/alpaca.py`, `src/data/fred.py`, `src/data/shiller.py`, `tests/test_sources.py`, `tests/fixtures/av_dividends_min.json`, `tests/fixtures/alpaca_snapshots_min.json`, `tests/fixtures/fred_aaa_min.json`

**Interfaces:**
- Produces:
  - `class AlphaVantageClient(fetch, cache, api_key, cfg)` with `dividends_by_year(ticker) -> tuple[dict[int, float], int | None, str | None]`, returning (by_year, coverage_start, error_note).
    - URL: `https://www.alphavantage.co/query?function=DIVIDENDS&symbol={T}&apikey={key}`.
    - Sums `amount` by `ex_dividend_date[:4]`.
    - `coverage_start` = `data.alphavantage.dividend_coverage_start` (1999) when `data` is non-empty, else None.
    - A response containing `Information` or `Note`, or lacking `data`, is **not cached**: return `({}, None, "<message, redacted>")`.
    - A daily call counter is stored in `cache_dir/av_budget.json` as `{date: count}`. Once it reaches `daily_limit`, the client returns `({}, None, "Alpha Vantage daily limit reached; rerun tomorrow")` without calling.
    - **Spacing:** network calls are at least `data.alphavantage.min_interval_s` (15 s) apart. Cache hits are not delayed. The client takes injectable `sleep: Callable[[float], None] = time.sleep` and `clock: Callable[[], float] = time.monotonic`, so tests never actually wait.
    - Every attempted network call counts against the budget, including throttled or error responses.
  - `class AlpacaClient(fetch, cache, key, secret, cfg)` with `latest_prices(tickers: list[str]) -> dict[str, float]`.
    - GET `{base_url}/v2/stocks/snapshots?symbols=A,B&feed=iex`, in batches of `batch_size`.
    - Headers: `APCA-API-KEY-ID`, `APCA-API-SECRET-KEY`.
    - Price = `latestTrade.p`, falling back to `dailyBar.c`, then `prevDailyBar.c`. Missing symbols are omitted.
    - Prices are **not cached**.
    - Assert at construction that `base_url` starts with `https://data.alpaca.markets`.
  - `class FredClient(fetch, cache, api_key, cfg)` with `aaa_yield() -> tuple[float | None, str]`, returning (decimal yield, as-of date).
    - URL: `https://api.stlouisfed.org/fred/series/observations?series_id=AAA&api_key=…&file_type=json&sort_order=desc&limit=12`.
    - Skips `"."` values. Percent is converted to decimal (6.03 → 0.0603).
  - `parse_shiller_rows(rows: list[list], earnings_avg_years: int) -> dict`: returns `{"cape": float, "cape_month": "YYYY-MM", "price": float, "price_month": str, "earnings_yield": float, "dividend_yield": float, "earnings_month": str}`.
    - The header row is the one whose column 0 equals `"Date"`. Columns are located by header text `P`, `D`, `E`, `CAPE`.
    - cape = the last row with a numeric CAPE.
    - price = the last row with a numeric P.
    - earnings_yield = mean(E at the last numeric-E month and 12 and 24 months before) / latest P.
    - dividend_yield = D / P at the last numeric-D month.
    - Date decimals: `month = round((x − int(x)) * 100)`.
  - `fetch_shiller(cache, cfg, fetch_bytes, fetch_text) -> dict`:
    - Downloads `page_url` HTML and finds the first `href` containing `ie_data.xls`; protocol-relative `//` is prefixed with `https:`.
    - Downloads the file, caches the raw bytes with `ttl_days`, opens it with `xlrd`, reads sheet `Data` into rows, and calls `parse_shiller_rows`.

- [ ] **Step 1: Write the fixtures** (hand-made, a few rows each).
- [ ] **Step 2: Failing tests**

```python
def test_shiller_decimal_month_october():
    rows = [["Date","P","D","E","CPI","Fraction","Rate GS10","Price","Dividend","Price","Earnings","Earnings","CAPE"],
            [2025.09, 6584.0, 78.48, 235.25] + [""]*8 + [38.58],
            [2025.1, 6735.7, 78.83, 237.04] + [""]*8 + [39.21],
            [2025.11, 6740.9, "", ""] + [""]*8 + [39.15]]
    out = parse_shiller_rows(rows, 1)
    assert out["earnings_month"] == "2025-10" and out["cape_month"] == "2025-11"

def test_shiller_earnings_yield_uses_3y_avg(): ...        # E at t, t-12, t-24 averaged / latest P

def test_av_throttle_body_not_cached(tmp_path):
    fetch = lambda url, h: {"Information": "rate limit ... apikey=SECRET"}
    by_year, start, err = AlphaVantageClient(fetch, DiskCache(tmp_path), "SECRET", cfg_stub).dividends_by_year("KO")
    assert by_year == {} and start is None and "SECRET" not in err
    assert not any(p.suffix == ".json" and "av_budget" not in p.name for p in tmp_path.rglob("*"))

def test_av_daily_budget_stops_calls(tmp_path): ...

def test_av_spaces_network_calls_but_not_cache_hits(tmp_path):
    sleeps = []; t = [0.0]
    client = AlphaVantageClient(fake_fetch, DiskCache(tmp_path), "K", cfg_stub, sleep=sleeps.append, clock=lambda: t[0])
    client.dividends_by_year("KO"); client.dividends_by_year("PG")   # 2 network calls, no time passes
    assert sleeps == [15]
    client.dividends_by_year("KO")                                    # cache hit
    assert sleeps == [15]
def test_av_sums_by_ex_date_year(tmp_path): ...
def test_alpaca_price_fallbacks_and_market_data_only(): ...   # latestTrade -> dailyBar -> prevDailyBar; bad base_url raises
def test_fred_skips_dot_and_converts_percent(): ...
```

- [ ] **Step 3: Run `uv run pytest tests/test_sources.py -v`.** Expected: FAIL.
- [ ] **Step 4: Implement** the four clients.
- [ ] **Step 5: Run `uv run pytest -v`.** Expected: PASS.
- [ ] **Step 6: Commit** `feat: add Alpha Vantage, Alpaca, FRED and Shiller clients`.

---

### Task 8: Market level

**Files:**
- Create: `src/market_level.py`, `tests/test_market_level.py`

**Interfaces:**
- Consumes: `MarketInputs` (Task 3).
- Produces:
  - `class MarketState(StrEnum)`: `HIGH`, `NORMAL`, `LOW`, `UNKNOWN`.
  - `@dataclass(frozen=True) MarketAssessment(state: MarketState, reasons: list[str], info: dict[str, float | bool | None], flags: list[str])`.
  - `assess_market(m: MarketInputs, cfg) -> MarketAssessment`, per RULES 4C:
    - HIGH if cape > cape_high **and** (not require_ey_below_bond_for_high, or earnings_yield < aaa_yield).
    - LOW if cape < cape_low.
    - Otherwise NORMAL.
    - UNKNOWN if cape is None, or if HIGH would depend on a missing yield.
    - HIGH flags: `"no_margin (M-4)"`, `"no_increase_in_stock_pct (M-4)"`.
    - `info` always includes:
      - `ey_to_bond` (M-2)
      - `div_to_bond` (M-2)
      - `two_thirds_rule_met` = div_yield ≥ div_to_bond_buy_ratio × aaa (M-3, informational)
      - `margin_10y` = 10 × (EY − aaa) (M-5, informational)
  - `apply_overrides(m: MarketInputs, cfg) -> MarketInputs`: replaces fields with any non-null `market.overrides` values and records `"manual override"` in `sources`.

- [ ] **Step 1: Failing tests**

```python
def test_high_requires_cape_and_ey_below_bond(cfg):
    m = MarketInputs(date(2026,10,26), cape=40.7, sp500_earnings_yield=0.038, sp500_dividend_yield=0.011, aaa_yield=0.0603)
    a = assess_market(m, cfg)
    assert a.state is MarketState.HIGH and "no_margin (M-4)" in a.flags
def test_cape_high_but_ey_above_bond_is_normal(cfg): ...    # cape 25, EY 0.07, aaa 0.06 -> NORMAL
def test_low_when_cape_below_10(cfg): ...
def test_unknown_when_cape_missing(cfg): ...
def test_info_two_thirds_rule(cfg):                          # div 0.04 vs aaa 0.06 -> met (0.04 >= 0.0400)
    ...
def test_overrides_replace_inputs(cfg): ...
```

- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: add market-level assessment (RULES 4C)`.

---

### Task 9: Allocation and rebalancing

**Files:**
- Create: `src/allocation.py`, `tests/test_allocation.py`

**Interfaces:**
- Consumes: `MarketState` (Task 8).
- Produces:
  - `clamp(pct: float, cfg) -> float`: A-1.
  - `target_stock_pct(state: MarketState, cfg) -> float`:
    - NORMAL/UNKNOWN → `default_stock`.
    - HIGH → `disquieted_stock` if `investor.disquieted`, else min(default, `high_max_stock`).
    - LOW → `max_stock` if `investor.confident_above_50`, else default.
    - Always clamped.
  - `initial_split(size: float, stock_pct: float) -> tuple[float, float]`.
  - `next_rebalance_date(after: date, cfg) -> date`: the next `rebalance_dates` month-day strictly after `after`.
  - `@dataclass(frozen=True) Rebalance(date: date, stock_value: float, bond_value: float, target_pct: float, current_pct: float, stock_trade: float)`. Positive `stock_trade` means move bonds → stocks.
  - `rebalance(as_of: date, stock_value: float, bond_value: float, target_pct: float) -> Rebalance`: trade = target × total − stock_value.

- [ ] **Step 1: Failing tests**

```python
def test_target_by_state(cfg):
    assert target_stock_pct(MarketState.NORMAL, cfg) == 0.50
    assert target_stock_pct(MarketState.HIGH, cfg) == 0.50
    assert target_stock_pct(MarketState.LOW, cfg) == 0.50                   # not confident
def test_high_disquieted_25(cfg): ...                                       # investor.disquieted -> 0.25
def test_low_confident_75(cfg): ...
def test_clamp_bounds(cfg): assert clamp(0.9, cfg) == 0.75 and clamp(0.1, cfg) == 0.25
def test_next_rebalance_dates(cfg):
    assert next_rebalance_date(date(2026,10,26), cfg) == date(2027,1,1)
    assert next_rebalance_date(date(2027,1,1), cfg) == date(2027,7,4)
def test_rebalance_trade():
    r = rebalance(date(2027,1,1), 30000, 20000, 0.5)
    assert r.stock_trade == -5000 and r.current_pct == 0.6
```

- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: add allocation targets and six-month rebalancing`.

---

### Task 10: DCA schedule

**Files:**
- Create: `src/dca.py`, `tests/test_dca.py`

**Interfaces:**
- Consumes: `MarketState`, `target_stock_pct`.
- Produces:
  - `@dataclass(frozen=True) DcaRow(date: date, amount: float, stock_amount: float, bond_amount: float, status: str, note: str)`. `status` is `scheduled`, `deferred` or `suspended`.
  - `build_schedule(start: date, state: MarketState, stock_pct: float, cfg) -> list[DcaRow]`:
    - Monthly rows on the 1st, for `horizon_years × 12` rows, each for `dca.amount`.
    - Split per DCA-3.
    - HIGH + `plan_is_new` → every row `deferred`, note "DCA-5 (p. 75): do not start a new plan while market is HIGH; re-run `market`".
    - HIGH + existing + `on_high_market == "suspend"` → `suspended` (DCA-4).
    - Otherwise `scheduled`, and the note on the first row says "re-check market level each period".
  - `default_start(today: date) -> date`: the first day of next month.

- [ ] **Step 1: Failing tests**

```python
def test_schedule_length_and_split(cfg):
    rows = build_schedule(date(2026,11,1), MarketState.NORMAL, 0.5, cfg)
    assert len(rows) == 240 and rows[0].stock_amount == 500 and rows[1].date == date(2026,12,1)
def test_new_plan_deferred_when_high(cfg): ...
def test_existing_plan_continues_when_high(cfg): ...        # plan_is_new False, on_high_market continue -> scheduled
def test_existing_plan_suspend_option(cfg): ...
def test_default_start_rolls_year(): assert default_start(date(2026,12,15)) == date(2027,1,1)
```

- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat: add monthly DCA schedule with market-level handling`.

---

### Task 11: Loader, CLI, CSV outputs, README, live smoke run

**Files:**
- Create: `src/data/loader.py`, `src/cli.py`, `tests/test_cli.py`
- Modify: `README.md`

**Interfaces:**
- Consumes: everything above.
- Produces:
  - `load_companies(tickers: list[str], edgar, av, alpaca, cfg) -> list[CompanyData]`:
    - Per ticker: CIK → SIC/name → company fields → dividends → price.
    - A ticker that isn't found gets a `CompanyData` with a note "ticker not found in EDGAR". Its criteria will be INSUFFICIENT_DATA.
  - `load_market(shiller_fn, fred, cfg, today) -> MarketInputs`: applies overrides.
  - `build_clients(cfg) -> Clients`: reads `.env`. Raises a clear error naming the **missing variable** (never its value) when a key or `SEC_USER_AGENT` is absent.
  - CLI: `uv run python -m src.cli {screen|market|plan} [--config config.yaml] [--as-of YYYY-MM-DD]`.
    - **`screen`** writes `outputs/screen_{date}.csv`:
      - One row per ticker.
      - Columns: `ticker, name, sector, overall, ch5_overall`, then `{rule}_status, {rule}_value, {rule}_threshold, {rule}_note` for every C14/C5 rule, then `C8-1_*`, `stability_index`, `notes`.
      - Also writes `outputs/portfolio_{date}.csv` with P-1 and C14-P1 over the `overall == PASS` names.
      - Prints counts per status.
    - **`market`** writes `outputs/market_{date}.csv` with every input, source and as-of, the state, reasons, flags and info. It also prints them.
    - **`plan`** runs `market`, then writes `outputs/plan_{date}.csv` and `outputs/dca_{date}.csv`:
      - `plan_{date}.csv` has portfolio size, target %, initial stock/bond dollars, per-holding dollars = stock dollars / `target_issues`, and the next rebalance date.
      - `dca_{date}.csv` has the schedule rows.
  - Pure CLI functions `write_screen_csv(rows, path)`, `write_market_csv(a, m, path)`, `write_plan_csv(...)`, `write_dca_csv(rows, path)` are tested directly.

- [ ] **Step 1: Failing tests.** These use `ScreenRow`, `MarketAssessment` and `DcaRow` objects built in the test, plus `tmp_path`:

```python
def test_screen_csv_has_why_columns(tmp_path, cfg):
    rows = screen_universe([make_company(ticker="AAA")], cfg, 2026)
    write_screen_csv(rows, tmp_path / "s.csv")
    header = (tmp_path / "s.csv").read_text().splitlines()[0]
    for col in ["overall", "C14-6_status", "C14-6_value", "C14-6_threshold", "C14-7_note", "C8-1_status"]:
        assert col in header
def test_missing_env_names_variable_not_value(monkeypatch, cfg): ...
def test_plan_csv_per_holding_dollars(tmp_path, cfg): ...   # 50000 * 0.5 / 25 = 1000
```

- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement** `loader.py` and `cli.py`.
- [ ] **Step 4: Run `uv run pytest -v`.** Expected: all PASS.
- [ ] **Step 5: Live smoke run.** This needs the network, `.env`, and `SEC_USER_AGENT`.

```bash
uv run python -m src.cli market
uv run python -m src.cli screen
uv run python -m src.cli plan
```

  Expected:
  - Three or four CSVs in `outputs/`.
  - `market` reports CAPE ≈ 40 with source "Shiller …, 2026-10", Aaa ≈ 0.060 from "FRED AAA, 2026-09", and state `HIGH`.
  - `dca` rows are `deferred`.
  - For the 10 tickers, the screen shows per-rule values with no Python errors. Report any rows that are `INSUFFICIENT_DATA` with their notes.
  - Confirm that no secret reached disk. This prints only a count:

    ```bash
    uv run python -c "from dotenv import dotenv_values; import pathlib; v=[x for k,x in dotenv_values('.env').items() if x]; print(sum(any(s in p.read_bytes().decode('latin-1') for s in v) for p in pathlib.Path('.cache').rglob('*') if p.is_file()))"
    ```

    Expected: `0`.

- [ ] **Step 6: README.** Cover:
  - Setup: `uv sync`, then `.env` keys including `SEC_USER_AGENT`.
  - The three commands and what each CSV column means.
  - Data sources and their limits:
    - Alpha Vantage's 25/day quota, so the first fill of large universes takes days.
    - EDGAR history.
    - The Shiller lag.
  - The M-10 behavioral note (p. 206) and the margin-of-safety framing (MS-1).
  - "Not investment advice; no trading."
- [ ] **Step 7: Commit** `feat: add data loader, CLI and CSV outputs`.

---

## Self-Review Notes

- **Spec coverage:**
  - `init.md` repo tree: all files map to tasks.
  - Screener per-criterion pass/fail with values: Tasks 4–5.
  - Market-high logic: Task 8.
  - Allocation and rebalancing: Task 9.
  - DCA: Task 10.
  - Data source with insufficient-history flags: Tasks 6–7 and the INSUFFICIENT_DATA statuses.
  - One test per rule: Tasks 4, 5, 8, 9, 10.
  - Portfolio size config: Task 1/11.
  - No trading: a global constraint, plus the Alpaca base-URL assertion.
- **Out of scope by RULES:** bond selection, enterprising-investor bargains (MS-8), 100% stocks.
- **Known data limits surfaced, not guessed:**
  - Prominence (C5-2b) is relative to the user's universe only.
  - Alpha Vantage dividends start in 1999.
  - Shiller earnings lag the price by several months. The as-of dates are printed.
