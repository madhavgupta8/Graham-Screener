# Current backend inventory: graham-screener (valuation formulas, rules, data fields)

Scope: read-only review of `/Users/madhavgupta/Projects/graham-screener` on 2026-12-06 (branch `main`, with uncommitted changes to `config.yaml`, `src/cli.py`, `src/data/loader.py`, `tests/test_cli.py`, plus untracked `src/web.py`, `web/`, `refs/`, `AnswerToQuestions.md`). `.env` was not opened. "Book" = *The Intelligent Investor*, 4th rev. ed. with Zweig commentary (`refs/The Intelligent Investor - BENJAMIN GRAHAM.pdf`); page numbers are printed book pages (PDF page = book page + 14, per RULES.md:8). Sources below are local files, linked as `file://` paths with line numbers.

## 1. Which rules exist in RULES.md, and which Open Questions are listed?

### Takeaway
RULES.md defines 32 rule/definition IDs across defensive stock selection (C5-*, C14-*, P-1, C14-P1, D-1..D-7, C8-1), allocation (A-1..A-7), DCA (DCA-1..6), market level (M-1..M-12, section 4C) and margin of safety (MS-1..MS-8). The Open Questions section says "None. All questions are resolved." None of the candidate formulas (Graham Number, NCAV, growth formula, F-Score, Z-Score, Magic Formula) has a rule ID. Only CAPE (M-12), earnings yield vs Aaa (C14-P1, M-5) and tangible book (D-5 note, C8-1) exist.

### Cited Findings
**Conventions**
- Status vocabulary: PASS / NEAR_MISS / FAIL / N/A / INSUFFICIENT_DATA. Ch. 14 decides PASS; Ch. 5 is a secondary screen (Decision Q5). — [RULES.md:25-32](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)
- [G] = Graham, [Z] = Zweig (both count as the book, Decision Q2). [EXT] = outside source, allowed only where the user asked (Decision Q9) or for data mechanics. — [RULES.md:9-10](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)

**Ch. 5 secondary screen (RULES.md:34-44)**
- C5-1: diversification 10 to about 30 issues, p. 114. P-1 supersedes it.
- C5-2a: market cap ≥ $10B (Zweig, p. 123 fn), `ch5.min_market_cap`.
- C5-2b: revenue rank in the first third of its 2-digit-SIC peers, p. 123, `ch5.prominence_quantile: 0.3334`.
- C5-2c: equity ÷ (equity + D-6 debt) ≥ 50% for industrials, ≥ 30% for utilities, p. 122.
- C5-3: 20 years of dividends, p. 115 (Decision Q6).
- C5-4a: P ≤ 25 × 7-year average EPS, p. 115.
- C5-4b: P ≤ 20 × TTM EPS, p. 115.

**Ch. 14 primary screen (RULES.md:46-58)**
- C14-1: market value ≥ $2B (Zweig p. 369).
- C14-2a: current ratio ≥ 2 (p. 348).
- C14-2b: D-6 debt ≤ working capital. The config key is misleadingly named `max_ltdebt_to_ncav: 1.0`, but it means working capital, not Graham's NCAV.
- C14-2c: utility debt ≤ 2 × equity (pp. 348, 356).
- C14-3: EPS > 0 in each of the last 10 years.
- C14-4: 20 years of dividends.
- C14-5: 3-year-average EPS growth ≥ ⅓ over 10 years (method p. 319).
- C14-6: P ≤ 15 × 3-year average EPS (p. 349).
- C14-7: P/B ≤ 1.5, **or** P/E(3-yr avg) × P/B ≤ 22.5 (p. 349; Decision Q7).

**Portfolio rules**
- P-1: target 25 holdings, warn below 20 or above 30.
- C14-P1: portfolio earnings yield ≥ high-grade bond rate, Moody's Aaa (p. 350; Zweig fn: max P/E = 100 ÷ bond yield). — [RULES.md:62-65](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)

**Sector handling**
- Utilities use C14-2c. Financials (SIC 6000-6799) get only C14-6, C14-7, C5-4a and C5-4b; everything else is N/A. Railroads are screened as industrials. — [RULES.md:67-76](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)

**Definitions (RULES.md:86-94)**
- D-1: diluted EPS.
- D-2: special items stay in multi-year averages.
- D-3: use averages, not a single year.
- D-4: stability index (informational, p. 333).
- D-5: book value = total stockholders' equity as reported. Zweig's tangible version is used only for C8-1.
- D-6: debt = LTD + current portion + short-term borrowings + leases.
- D-7: continuing-operations diluted EPS for growth (an [EXT] FASB/CFA source).

**Informational flag**
- C8-1: P/TBV ≤ 1.33 ("not more than one-third above" tangible-asset value, pp. 199-200). It does not affect PASS. — [RULES.md:100](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)

**Allocation, DCA and market level**
- Allocation A-1..A-7: stocks 25-75%, default 50/50, Zweig's six-month rebalancing. — [RULES.md:106-117](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)
- DCA-1..DCA-6. — [RULES.md:123-130](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)
- Market level:
  - M-1..M-5 and M-12 (Shiller CAPE: >20 poor, <10 handsome; Zweig pp. 85-86).
  - Table 3-3 ratios (P/E on 3-yr EPS, EY/bond, DY/bond).
  - The 4C trigger: HIGH = CAPE > 20 AND S&P earnings yield < Aaa; LOW = CAPE < 10.
  - M-3's ⅔ dividend/bond rule is informational only.
  - [RULES.md:138-179](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)
- Margin of safety: MS-1..MS-7 map to existing rules. **MS-8, "Bargains at ≤ ⅔ of value are for the enterprising investor" (p. 520), is marked "Not implemented."** — [RULES.md:185-194](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)

**Data needs and decisions**
- Data needs table: Alpaca snapshots (price only), EDGAR XBRL (balance sheet, EPS, shares, SIC), Alpha Vantage DIVIDENDS (from 1999), Shiller `ie_data.xls`, FRED `AAA`. — [RULES.md:198-211](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)
- Decisions Log Q1-Q20. Open Questions: "None. All questions are resolved." — [RULES.md:226-253](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)

### Inferences
- RULES.md:213-222 is a stray, malformed second copy of the data-needs table. It starts with `---|---|---|---|` and contains an outdated line saying C14-4 dividends come from "EDGAR XBRL (≈2009+) → insufficient", which conflicts with the Alpha Vantage row at line 208. A writer editing section 6 should clean it up.
- Every candidate formula except CAPE, earnings yield vs Aaa and tangible book is outside the current rule set. Each needs a new rule ID and a decision entry, plus an Open Question if the source is not in `refs/` (CLAUDE.md "Source of truth").

### Gaps
- None for this question.

## 2. What is in config.yaml, src/, loader, web.py, cli.py and tests?

### Takeaway
The code mirrors RULES.md one-to-one: `src/metrics.py` (11 metric helpers), `src/screener.py` (C14/C5/C8 criteria and portfolio checks), `src/market_level.py` (4C state plus M-2/M-3/M-5 info). The data layer fetches only latest-instant balance-sheet items, annual EPS, revenue and shares from EDGAR; prices from Alpaca snapshots; dividends from Alpha Vantage; CAPE, P, E and D from Shiller; and Aaa from FRED. `web.py` and `cli.py` only present these results.

### Cited Findings
**config.yaml (64 lines)**
- Sections: `portfolio`, `screen.near_miss_tolerance: 0.10`, `sectors` (SIC ranges), `ch14.*` (lines 7-19), `ch5.*` (20-28), `ch8.max_p_tbv: 1.333` (29), `debt.include_*` (30), `allocation` (31-35), `investor` (36), `market.*` (37-45: cape_high 20, cape_low 10, high_max_stock 0.50, disquieted_stock 0.25, div_to_bond_buy_ratio 0.6667, earnings_avg_years 3, overrides), `dca` (46-52), `data.*` (53-63: EDGAR ttl and rate, cik_overrides XOM, alphavantage limits, alpaca base_url/feed iex, fred series AAA, shiller page_url) and `web` (64, uncommitted). — [config.yaml:1-64](file:///Users/madhavgupta/Projects/graham-screener/config.yaml)
- No config keys exist for any candidate formula: no growth-formula multiplier (8.5, 2), no NCAV discount (⅔), no Graham Number constant, no F-Score or Z-Score thresholds. — [config.yaml](file:///Users/madhavgupta/Projects/graham-screener/config.yaml)

**src/metrics.py: helpers and their docstring rule IDs**
- `avg_eps` (C14-6 p. 349 / C14-5 p. 319) — line 5
- `market_cap` (C14-1, no page) — line 13
- `total_debt` (D-6 p. 122) — line 20
- `working_capital` (C14-2b, no page) — line 37
- `pe` (C14-6 p. 349) — line 44
- `pb` (C14-7 p. 349) — line 51
- `p_tbv` (C8-1 pp. 199-200; tbv = equity − goodwill − intangibles, None if ≤ 0) — lines 59-67
- `eps_for_growth` (D-7, no page) — line 70
- `eps_growth` (C14-5) — line 77
- `stability_index` (D-4 p. 333) — line 95
- `earnings_yield_avg3` (C14-6 p. 349; 3-yr avg EPS ÷ price) — line 111
- Source: [src/metrics.py:1-116](file:///Users/madhavgupta/Projects/graham-screener/src/metrics.py)

**src/screener.py**
- Criteria `crit_size`, `crit_current_ratio`, `crit_debt_vs_working_capital`, `crit_utility_debt_to_equity`, `crit_earnings_stability`, `_dividend_record`, `crit_dividend_record`, `crit_earnings_growth`, `crit_pe_3yr`, `crit_price_to_book` (lines 39-207).
- Ch. 5 criteria `crit_c5_*` (218-304).
- `info_near_tangible_book` (C8-1, 307-313).
- `ScreenRow` dataclass with `results`, `info` and `stability_index` (316-327).
- `screen_company` (330-346) runs the C14 list, the C5 list and `info=[C8-1]`.
- `check_diversification` (P-1) and `check_portfolio_earnings_yield` (C14-P1: equal-weight mean of `earnings_yield_avg3` ≥ Aaa, tolerance literal 0.0 justified in the docstring) (354-378).
- Source: [src/screener.py:1-378](file:///Users/madhavgupta/Projects/graham-screener/src/screener.py)

**src/market_level.py**
- `MarketState` HIGH/NORMAL/LOW/UNKNOWN.
- `apply_overrides`.
- `_info` computes `ey_to_bond`, `div_to_bond`, `two_thirds_rule_met` and `margin_10y = 10*(ey-aaa)`. The literal 10 is commented as "part of the metric's definition" (M-5).
- `assess_market` implements 4C.
- Source: [src/market_level.py:13-94](file:///Users/madhavgupta/Projects/graham-screener/src/market_level.py)

**src/results.py**
- `check_max`, `check_min`, `check_count`, `na`, `insufficient`, `fail` and `overall_status`. The roll-up order is FAIL > INSUFFICIENT_DATA > NEAR_MISS > PASS. — [src/results.py:28-97](file:///Users/madhavgupta/Projects/graham-screener/src/results.py)

**Other src modules**
- `allocation.py`: A-1..A-3.
- `dca.py`: DCA-1..6.
- `sectors.py`: Q12.
- `config.py`: `load_config`.
- Source: [src/allocation.py](file:///Users/madhavgupta/Projects/graham-screener/src/allocation.py), [src/dca.py](file:///Users/madhavgupta/Projects/graham-screener/src/dca.py), [src/sectors.py](file:///Users/madhavgupta/Projects/graham-screener/src/sectors.py)

**Data model**
- `CompanyData` fields:
  - Identity and price: `ticker`, `name`, `sic`, `price`, `shares_outstanding`.
  - Earnings: `eps_diluted{fy}`, `eps_cont_ops_diluted{fy}`, `eps_ttm`.
  - Dividends: `dividends_by_year{cal yr}`, `dividend_coverage_start`.
  - Income and balance sheet: `revenue` (latest FY only), `current_assets`, `current_liabilities`, `long_term_debt`, `current_portion_ltd`, `short_term_borrowings`, `lease_liabilities`, `equity`, `goodwill`, `intangibles`.
  - Other: `latest_fiscal_year`, `notes`.
  - Source: [src/data/models.py:6-29](file:///Users/madhavgupta/Projects/graham-screener/src/data/models.py)
- `MarketInputs`: `as_of`, `cape`, `sp500_earnings_yield` (3-yr avg E ÷ latest P), `sp500_dividend_yield`, `aaa_yield` (decimal), `sources`. — [src/data/models.py:32-39](file:///Users/madhavgupta/Projects/graham-screener/src/data/models.py)

**EDGAR XBRL tags fetched (src/data/edgar.py)**
- Annual 10-K FY duration facts (350-380 days, latest filing wins): `EarningsPerShareDiluted`, `IncomeLossFromContinuingOperationsPerDilutedShare`, and revenue from the first of `Revenues` / `RevenueFromContractWithCustomerExcludingAssessedTax` / `SalesRevenueNet` (latest FY only). — [src/data/edgar.py:11,20,73-86,164-180](file:///Users/madhavgupta/Projects/graham-screener/src/data/edgar.py)
- Latest-instant balance-sheet facts from 10-K/10-Q, with a staleness floor at the latest FY end:
  - `AssetsCurrent`, `LiabilitiesCurrent`.
  - `LongTermDebtNoncurrent`, falling back to `LongTermDebt` − `LongTermDebtCurrent` at a common end; also `LongTermDebtCurrent` itself.
  - `ShortTermBorrowings`, falling back to `CommercialPaper`.
  - The sum of `OperatingLeaseLiabilityNoncurrent`, `OperatingLeaseLiabilityCurrent`, `FinanceLeaseLiabilityNoncurrent` and `FinanceLeaseLiabilityCurrent`.
  - `StockholdersEquity`, falling back to `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` (with a note).
  - `Goodwill`, `IntangibleAssetsNetExcludingGoodwill`.
  - Source: [src/data/edgar.py:12-13,18,88-127,182-201](file:///Users/madhavgupta/Projects/graham-screener/src/data/edgar.py)
- From `dei`: `EntityCommonStockSharesOutstanding`, summed across classes at the latest end. — [src/data/edgar.py:129-137](file:///Users/madhavgupta/Projects/graham-screener/src/data/edgar.py)
- TTM EPS = FY EPS + current 10-Q YTD − prior-year YTD (`EarningsPerShareDiluted`). — [src/data/edgar.py:139-156](file:///Users/madhavgupta/Projects/graham-screener/src/data/edgar.py)
- From the submissions API: SIC and name. — [src/data/edgar.py:58-61](file:///Users/madhavgupta/Projects/graham-screener/src/data/edgar.py)

**Alpaca (market data only)**
- `ALLOWED_HOST = "https://data.alpaca.markets"`; a base_url not on that host raises.
- One endpoint, `/v2/stocks/snapshots?symbols=…&feed=iex`.
- Price = `latestTrade.p`, else `dailyBar.c`, else `prevDailyBar.c`. Prices are never cached.
- Source: [src/data/alpaca.py:5-37](file:///Users/madhavgupta/Projects/graham-screener/src/data/alpaca.py)
- Alpaca supplies only price. Shares come from EDGAR (RULES.md:204).

**Other sources**
- Alpha Vantage: only `function=DIVIDENDS`, summed by ex-date year, with a daily budget of 25 and the key redacted. — [src/data/alphavantage.py:10,35-71](file:///Users/madhavgupta/Projects/graham-screener/src/data/alphavantage.py)
- FRED: series `AAA` (config), latest non-"." observation ÷ 100. — [src/data/fred.py:5-32](file:///Users/madhavgupta/Projects/graham-screener/src/data/fred.py)
- Shiller: parses columns P, D, E and CAPE from the `Data` sheet. Returns `cape`, `price`, `earnings_yield` (mean of E at 12-month steps over `earnings_avg_years` ÷ latest P) and `dividend_yield`. — [src/data/shiller.py:30-60](file:///Users/madhavgupta/Projects/graham-screener/src/data/shiller.py)

**src/data/loader.py**
- `REQUIRED_ENV` names `SEC_USER_AGENT`, `ALPACA_KEY`, `ALPACA_SECRET`, `ALPHA_VANTAGE_KEY` and `FRED_API_KEY`. A missing key raises with the variable name only. — [src/data/loader.py:20,34-51](file:///Users/madhavgupta/Projects/graham-screener/src/data/loader.py)
- `load_companies` runs CIK → SIC/name → `company_fields` → AV dividends, then one batched Alpaca price call. — [src/data/loader.py:54-90](file:///Users/madhavgupta/Projects/graham-screener/src/data/loader.py)
- `load_peers` (uncommitted) loads SIC and revenue from EDGAR only, for C5-2b. — [src/data/loader.py:93-108](file:///Users/madhavgupta/Projects/graham-screener/src/data/loader.py)
- `load_market` combines Shiller and FRED, then applies overrides. — [src/data/loader.py:120-143](file:///Users/madhavgupta/Projects/graham-screener/src/data/loader.py)

**src/web.py (untracked)**
- A loopback-only JSON API. `_LIMITS` maps each rule ID to a config key and direction for the dashboard. A new rule must be added here to show a numeric limit.
- Functions: `screen_json`, `market_json`, `plan_json`, `config_json`, jobs for market/screen/plan/check, and `/api/state` and `/api/config`.
- Source: [src/web.py:28-46,76-190,240-249](file:///Users/madhavgupta/Projects/graham-screener/src/web.py)
- `web/app.js` keeps per-rule UI labels and explanations (for example `"C8-1"` at line 42) and renders `row.info` as "For information only" (lines 643-664). A new metric needs an entry there too. — [web/app.js:42-43,643-664](file:///Users/madhavgupta/Projects/graham-screener/web/app.js)

**src/cli.py**
- Commands `screen`, `market`, `plan` and `check TICKER`. `check` is new in the uncommitted diff.
- CSV writers: `write_screen_csv`, `write_portfolio_csv`, `write_market_csv`, `write_plan_csv`, `write_dca_csv`.
- `run_screen` / `run_check` / `run_market` / `run_plan`.
- Source: [src/cli.py:1-244](file:///Users/madhavgupta/Projects/graham-screener/src/cli.py)

**Tests**
- 16 test files, about 152 test functions.
- Metric tests cover `avg_eps`, `pe`/`pb`, `total_debt`, `eps_growth`, `stability_index`, and market cap / working capital / p_tbv / yield (`test_market_cap_working_capital_p_tbv_and_yield`, line 63). — [tests/test_metrics.py](file:///Users/madhavgupta/Projects/graham-screener/tests/test_metrics.py)
- EDGAR tag tests: 22 tests, including missing tags, staleness, leases, commercial paper and units. — [tests/test_edgar.py](file:///Users/madhavgupta/Projects/graham-screener/tests/test_edgar.py)
- Fixtures are minimal JSON. — `tests/fixtures/edgar_companyfacts_min.json` etc.

### Inferences
- Some docstrings miss the page part of the CLAUDE.md rule: `market_cap` ("C14-1:"), `working_capital` ("C14-2b:") and `eps_for_growth` ("D-7:"). `_tol` has no docstring. New code should cite ID and page.
- The only per-company "info" slot is `ScreenRow.info` (currently `[C8-1]`). It is the natural place for informational valuation figures (Graham Number, NCAV, intrinsic value) that must not change PASS, the same way C8-1 was handled under Decision Q19.

### Gaps
- `src/cli.py` and `src/web.py` were read at the function-signature level, not line by line. Nothing in them computes valuation metrics.

## 3. What is in refs/ and AnswerToQuestions.md?

### Takeaway
`refs/` contains only the book PDF and an Alpha Vantage API documentation dump. The book contains Graham's growth-stock formula (p. 295, **without** the 4.4/Y bond adjustment), net-current-asset bargain issues (pp. 381, 390-393), the 22.5 product (p. 349), tangible book (pp. 198-200), Shiller CAPE (Zweig pp. 85-86) and earnings yield vs bonds (pp. 350, 514-516). It does **not** contain the Piotroski F-Score, the Altman Z-Score (Altman appears only as a junk-bond default-research citation, p. 147 fn), Greenblatt's Magic Formula, or the 4.4/Y revision. AnswerToQuestions.md holds the user's answers to Q1-Q20.

### Cited Findings
- `refs/` contents: `The Intelligent Investor - BENJAMIN GRAHAM.pdf` (5.5 MB) and `alphaVantageDocumentation.md` (313 KB). — [refs/](file:///Users/madhavgupta/Projects/graham-screener/refs/)
- **Growth formula:** "Value = Current (Normal) Earnings × (8.5 plus twice the expected annual growth rate)." The growth figure is the rate "expected over the next seven to ten years." — [Book p. 295 (PDF p. 309)](file:///Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
  - Table 11-4 multipliers: 8.5 / 13.5 / 18.5 / 22.9 / 28.5 / 37.1 / 48.5 for growth rates of 0 / 2.5 / 5 / 7.2 / 10 / 14.3 / 20%. — p. 296.
  - Endnote 7: Graham does "not suggest that this formula gives the 'true value'" of a growth stock. It only approximates more elaborate calculations. — p. 585 (PDF p. 599).
  - A text search of the PDF found no "4.4" or Aaa-yield adjustment attached to the formula. The V = EPS(8.5+2g)·4.4/Y version is therefore **not in refs/**.
- **NCAV / net-nets:**
  - Buying "at a price less than the applicable net current assets alone—after deducting all prior claims, and counting as zero the fixed and other assets." — book p. 391 (PDF p. 405).
  - The "Bargain Issues, or Net-Current-Asset Stocks" section begins on p. 390.
  - Graham-Newman bought "typically at two-thirds or less of such stripped-down asset value." — p. 381 (PDF p. 395).
  - National Presto was sold below net-current-asset value. — pp. 168-169.
  - RULES.md MS-8 (p. 520, "≤ ⅔ of value") is already listed as not implemented.
  - Source: [refs PDF](file:///Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- **Enterprising investor's screen (Ch. 15)** includes "Price: Less than 120% net tangible assets." — book p. 386 (PDF p. 400). It is not in RULES.md.
- **Search for other formulas:** "Piotroski" and "Greenblatt / magic formula" have zero matches in the PDF text. "Altman" appears only on p. 147, in a footnote citing Altman & Bana on high-yield bond defaults. "Shiller" appears on pp. 85, 86 and 618. — text search of the [refs PDF](file:///Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- **Alpha Vantage documentation** in `refs/` covers fundamentals endpoints not used by the code: `Company Overview` (marked Premium, line 1831), `INCOME_STATEMENT` (2016), `BALANCE_SHEET` (2051), `CASH_FLOW` (2086), `SHARES_OUTSTANDING` (2121), `Earnings Estimates` (2195) and `TREASURY_YIELD` (3489). — [refs/alphaVantageDocumentation.md](file:///Users/madhavgupta/Projects/graham-screener/refs/alphaVantageDocumentation.md)
- **AnswerToQuestions.md** holds 24 lines of terse answers. For example, "9. Go outside the book to find a credible formula. Add it in the rules and give reference where you got it from," and "19. informational." — [AnswerToQuestions.md:1-23](file:///Users/madhavgupta/Projects/graham-screener/AnswerToQuestions.md)

### Inferences
- Answer 9 sets a precedent: an outside formula is allowed if RULES.md records it as [EXT] with a reference (as D-7 did). Piotroski, Altman Z, Magic Formula and the 4.4/Y variant would each need that treatment plus a user decision, because CLAUDE.md makes `refs/` the source of truth.
- Book-grounded additions with existing citations:
  - Growth formula (p. 295)
  - NCAV bargain test (pp. 381, 390-391)
  - Graham Number, derived from the 22.5 product (p. 349)
  - Enterprising P/NTA ≤ 1.2 (p. 386)
  - MS-8 (p. 520)

### Gaps
- PDF-to-book page mapping used the RULES.md convention (book = PDF − 14) and matched printed page headers on the pages checked. Pages were not verified individually beyond those shown.
- Zweig's commentary on Ch. 11 and Ch. 15 was not fully read for warnings about the formula or NCAV; only keyword searches were run.

## 4. Status of each candidate formula and missing input fields

### Takeaway
- Already implemented: CAPE (market level only), earnings yield vs Aaa (portfolio and market level), tangible book (as P/TBV, informational).
- Partly implemented: Graham Number (only as the equivalent PE×PB ≤ 22.5 test inside C14-7, with 3-yr EPS).
- Missing: NCAV/net-net, the Graham growth/intrinsic-value formula, F-Score, Altman Z and Magic Formula.
- The loader lacks total liabilities, preferred stock, total assets, net income, EBIT, retained earnings, operating cash flow, gross profit, PP&E and any prior-year balance-sheet values.

### Cited Findings
| Candidate | Status | Existing code / rule | Inputs present | Inputs missing from loader |
|---|---|---|---|---|
| Graham Number √(22.5·EPS·BVPS) | **Partial**: an equivalent test, not a value. C14-7 passes if P/E(3y) × P/B ≤ 22.5, which is algebraically P ≤ √(22.5·EPS₃ᵧ·BVPS). No per-share value is output. | `crit_price_to_book` [src/screener.py:184-207](file:///Users/madhavgupta/Projects/graham-screener/src/screener.py); `ch14.max_pe_x_pb: 22.5` [config.yaml:19](file:///Users/madhavgupta/Projects/graham-screener/config.yaml); rule C14-7 [RULES.md:58](file:///Users/madhavgupta/Projects/graham-screener/RULES.md) | EPS (3-yr avg), equity, shares | none (BVPS = equity ÷ shares can be derived) |
| NCAV / net-net: (current assets − total liabilities − preferred) ÷ shares; buy at ≤ ⅔ | **Missing**. "Working capital" (CA − CL) exists for C14-2b but is not NCAV. MS-8 is marked "Not implemented." | `working_capital` [src/metrics.py:37-41](file:///Users/madhavgupta/Projects/graham-screener/src/metrics.py); MS-8 [RULES.md:194](file:///Users/madhavgupta/Projects/graham-screener/RULES.md) | `AssetsCurrent`, shares | **`Liabilities`** (total), noncurrent liabilities, **preferred stock** (`PreferredStockValue`), and `LiabilitiesAndStockholdersEquity` as a derivation path. Note: config key `max_ltdebt_to_ncav` is a misnomer. |
| Graham growth formula V = EPS·(8.5 + 2g) (p. 295) and the 4.4/Y variant | **Missing**. No growth-rate projection exists; C14-5 computes a 10-year total change ratio, not an annual g. | `eps_growth` [src/metrics.py:77-92](file:///Users/madhavgupta/Projects/graham-screener/src/metrics.py) | EPS history (annual g can be derived as a CAGR from the existing EPS series); Aaa yield Y from FRED ([src/data/fred.py](file:///Users/madhavgupta/Projects/graham-screener/src/data/fred.py)) | Forecast g (the book specifies an *expected* 7-10 yr rate; MS-4/M-9 forbid forecasts, [RULES.md:163,190](file:///Users/madhavgupta/Projects/graham-screener/RULES.md)). The 4.4 constant is not in refs/. |
| Earnings yield vs AAA | **Implemented**. Portfolio level: C14-P1 (equal-weight 3-yr EY ≥ Aaa). Market level: EY/Aaa, `margin_10y`, HIGH trigger. Per stock: `earnings_yield_avg3` is computed but not shown as a per-stock criterion. | [src/screener.py:363-378](file:///Users/madhavgupta/Projects/graham-screener/src/screener.py); [src/market_level.py:43-55](file:///Users/madhavgupta/Projects/graham-screener/src/market_level.py); [src/metrics.py:111-116](file:///Users/madhavgupta/Projects/graham-screener/src/metrics.py) | EPS, price, Aaa | none (the per-stock display only needs wiring) |
| Piotroski F-Score (9 signals) | **Missing**; not in refs | none | EPS history, current assets/liabilities (latest only), shares (latest only) | Net income, total assets (current and prior year), operating cash flow, long-term debt prior year, current ratio prior year, shares prior year, gross profit/margin, revenue prior year. The loader keeps only **latest** instants and latest-FY revenue ([src/data/edgar.py:88-102,175-180](file:///Users/madhavgupta/Projects/graham-screener/src/data/edgar.py)). |
| Altman Z-Score | **Missing**; not in refs (Altman cited only for junk bonds, p. 147) | none | current assets/liabilities (working capital), market cap, revenue | `Assets` (total), `RetainedEarningsAccumulatedDeficit`, EBIT (`OperatingIncomeLoss`), `Liabilities` (total) |
| Magic Formula (Greenblatt: EBIT/EV and EBIT/(NWC + net fixed assets)) | **Missing**; not in refs | none | market cap, D-6 debt, working capital | EBIT (`OperatingIncomeLoss`), cash (`CashAndCashEquivalentsAtCarryingValue`), net PP&E (`PropertyPlantAndEquipmentNet`), minority interest and preferred stock for EV |
| CAPE | **Implemented** for the S&P 500 only (Shiller CAPE column, 4C HIGH/LOW). No per-company 10-yr real-EPS P/E; the closest is C5-4a's 7-yr nominal average P/E. | [src/data/shiller.py:30-60](file:///Users/madhavgupta/Projects/graham-screener/src/data/shiller.py); [src/market_level.py:58-94](file:///Users/madhavgupta/Projects/graham-screener/src/market_level.py); `market.cape_high/low` [config.yaml:38-39](file:///Users/madhavgupta/Projects/graham-screener/config.yaml) | Market-level CAPE | A per-stock CAPE would need a CPI series (none fetched) and 10 yrs of EPS (available) |
| Tangible book value | **Implemented** as P/TBV (C8-1, informational, ≤ 1.333). TBV = equity − Goodwill − IntangibleAssetsNetExcludingGoodwill; missing goodwill or intangibles count as 0. TBV per share is not output. | [src/metrics.py:59-67](file:///Users/madhavgupta/Projects/graham-screener/src/metrics.py); [src/screener.py:307-313](file:///Users/madhavgupta/Projects/graham-screener/src/screener.py) | `Goodwill`, `IntangibleAssetsNetExcludingGoodwill`, equity | Preferred stock is not subtracted. Ch. 15's "< 120% net tangible assets" (p. 386) is not encoded. |

- Overall data limits that block several candidates:
  - No total `Assets` and no total `Liabilities`.
  - No income-statement items other than EPS and latest revenue: no `NetIncomeLoss`, `OperatingIncomeLoss`, `GrossProfit` or `InterestExpense`.
  - No cash-flow items (`NetCashProvidedByUsedInOperatingActivities`).
  - No `RetainedEarningsAccumulatedDeficit`, `CashAndCashEquivalentsAtCarryingValue`, `PropertyPlantAndEquipmentNet`, `PreferredStockValue` or `MinorityInterest`.
  - No multi-year balance-sheet history.
  - Source: [src/data/edgar.py:190-203](file:///Users/madhavgupta/Projects/graham-screener/src/data/edgar.py)
- `CompanyData` would need new fields for any of these. — [src/data/models.py:6-29](file:///Users/madhavgupta/Projects/graham-screener/src/data/models.py)

### Inferences
- **Cheapest additions using existing data, book-cited:**
  1. Graham Number per share and price ÷ Graham Number. Inputs: equity ÷ shares, and the 3-yr EPS already used in C14-7; derived from p. 349.
  2. Per-stock earnings yield vs Aaa, from existing metrics (pp. 350, 514-516).
  3. TBV per share (C8-1 inputs).
- **Small loader additions:**
  - NCAV needs `Liabilities` and `PreferredStockValue`. There is a fallback when `Liabilities` is absent (some filers omit it): `LiabilitiesAndStockholdersEquity` − equity (including NCI).
  - Altman Z needs `Assets`, `RetainedEarningsAccumulatedDeficit` and `OperatingIncomeLoss`.
  - These can reuse the `_instant` / `_annual` helpers.
- **Large additions:** Piotroski needs prior-year instants and cash-flow data, which means a new `_instant_at(fy)` helper for balance-sheet values at a given fiscal-year end.
- **Graham growth formula:** g must be a historical EPS CAGR (to respect MS-4 and M-9, "no forecasts"). That is a deviation from the book's "expected" rate and needs an explicit decision. The 4.4/Y bond adjustment has no source in refs/ and needs an [EXT] citation or an Open Question.
- **Financials:** RULES.md marks non-price tests N/A for financials (Q12a). NCAV, Altman Z and the Magic Formula are generally inappropriate for banks, so new rules should declare sector applicability.

### Gaps
- XBRL tag availability for the missing fields was not verified against live EDGAR data or fixtures. `tests/fixtures/edgar_companyfacts_min.json` contains only the tags currently used. Coverage rates of `Liabilities` and `PreferredStockValue` across the 30-ticker universe are unknown.
- Alpha Vantage `BALANCE_SHEET` / `INCOME_STATEMENT` / `CASH_FLOW` could supply these fields, but the free key allows only 25 calls per day and is already used for dividends ([config.yaml:60](file:///Users/madhavgupta/Projects/graham-screener/config.yaml)). Whether those endpoints are premium on this key was not checked.

## 5. Project rules from CLAUDE.md, and how a new formula must fit them

### Takeaway
A new formula needs four things:
1. A RULES.md row with an ID, a page citation, [G]/[Z]/[EXT] provenance and a code mapping (plus an Open Question or decision if it is not in refs/).
2. Its constants in config.yaml only.
3. A docstring that cites the ID and page.
4. Data from EDGAR or the existing sources: price only from Alpaca's `data.alpaca.markets` snapshot route, and no logging of `.env` values.

Following existing patterns, it should return a `CriterionResult` via `check_min` / `check_max` and be wired into `ScreenRow.info` (informational) or the C14/C5 lists, plus `web._LIMITS`, `web/app.js` labels, the CLI CSV columns and tests.

### Cited Findings
- **CLAUDE.md rules:**
  - Source of truth is `RULES.md` and `refs/` only, with unknowns listed as Open Questions.
  - Every function docstring names the rule ID and page.
  - Thresholds go in `config.yaml`, never in code.
  - Alpaca market-data endpoint only, with no broker/order/position/account routes.
  - Never print or log `.env` values.
  - Source: [CLAUDE.md](file:///Users/madhavgupta/Projects/graham-screener/CLAUDE.md)
- **Enforcement already in code:**
  - The Alpaca host guard raises unless `base_url` starts with `https://data.alpaca.markets`. — [src/data/alpaca.py:5,12-13](file:///Users/madhavgupta/Projects/graham-screener/src/data/alpaca.py)
  - The cache redacts `apikey` / `api_key` from URLs. — [src/data/cache.py:11-12](file:///Users/madhavgupta/Projects/graham-screener/src/data/cache.py)
  - HTTP errors carry only redacted URLs. — [src/data/http.py:1](file:///Users/madhavgupta/Projects/graham-screener/src/data/http.py)
  - The AV client redacts its key. — [src/data/alphavantage.py:32-33](file:///Users/madhavgupta/Projects/graham-screener/src/data/alphavantage.py)
  - The env check names the missing variable only. — [src/data/loader.py:38-43](file:///Users/madhavgupta/Projects/graham-screener/src/data/loader.py)
  - The web layer reports non-data errors by type, never by message. — [src/web.py:127-133](file:///Users/madhavgupta/Projects/graham-screener/src/web.py)
- **Precedents for literals in code:**
  - The C14-P1 tolerance literal 0.0 is documented as "a rule property." — [src/screener.py:367-368](file:///Users/madhavgupta/Projects/graham-screener/src/screener.py)
  - M-5's `10 *` horizon is commented as part of the metric's definition. — [src/market_level.py:53-54](file:///Users/madhavgupta/Projects/graham-screener/src/market_level.py)
  - XBRL tag lists and `ANNUAL_DAYS` are treated as data-format parameters, not thresholds. — [src/data/edgar.py:14,19](file:///Users/madhavgupta/Projects/graham-screener/src/data/edgar.py)
- **Precedent for outside formulas:** D-7 used [EXT] references (FASB ASU 2015-01, Deloitte, CFA Institute) after the user answered Q9. — [RULES.md:94](file:///Users/madhavgupta/Projects/graham-screener/RULES.md); [AnswerToQuestions.md:11](file:///Users/madhavgupta/Projects/graham-screener/AnswerToQuestions.md)
- **Precedent for informational-only metrics:** C8-1 (Decision Q19) lives in `ScreenRow.info` and does not affect `overall`. — [src/screener.py:307-346](file:///Users/madhavgupta/Projects/graham-screener/src/screener.py)

### Inferences
- **Constants to put in config:**
  - Graham Number: reuse `ch14.max_pe_x_pb` (22.5) rather than a new literal.
  - Growth formula: `8.5`, `2` and the 7-10 yr horizon need config keys (for example `ch11.base_pe: 8.5`, `ch11.growth_multiplier: 2`).
  - NCAV: the ⅔ discount needs a key (for example `ch15.max_price_to_ncav: 0.6667`). Ch. 15's 120% NTA would be a similar key.
  - Altman, Piotroski and Magic Formula: their coefficients and cutoffs (for example Z zones 1.81 / 2.99) would all have to live in config. Whether regression coefficients count as "thresholds" or as definitional constants (like the M-5 `10`) is a judgment call to raise as an Open Question.
- **Rule-ID scheme:** a chapter-based scheme fits the existing one, for example:
  - C11-1 for the growth formula (p. 295)
  - C15-x for NCAV (pp. 390-391) and NTA (p. 386)
  - MS-8 activation (p. 520)
  - EXT-x for Piotroski, Altman and Greenblatt
- **Docs to update:** RULES.md Open Questions is currently "None." Adding non-book formulas means re-opening it, and the README should keep "not investment advice" wording.

### Gaps
- No automated check (lint or test) enforces the docstring-citation or no-magic-number rules. Compliance is by convention only; no such test was found in `tests/`.
