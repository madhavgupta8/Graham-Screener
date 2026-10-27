# RULES.md — Graham Defensive Investor Rules

Extracted from the single source of truth in `refs/`:
**Benjamin Graham, *The Intelligent Investor*, Fourth Revised Edition (1973 text), with commentary by Jason Zweig (HarperBusiness, 2003 printing).** Confirmed as the authority (Decision Q1).

## Conventions

- **Citations** use the *printed* book page numbers (PDF page = book page + 14).
- **[G]** = Graham's text. **[Z]** = Jason Zweig's 2003 footnotes and commentary. **Both count as the book** (Decision Q2). Where they differ, the rule table states which one is implemented.
- **[EXT]** = a source outside the book. These are used only where you explicitly asked for one (Decision Q9) or for pure data mechanics (industry codes). Each [EXT] item names its reference.
- **Quotes** are kept short. Everything else is a close paraphrase.
- **Dollar figures** are in Graham's 1971–72 dollars unless noted.
- **Code mapping** names the planned function and `config.yaml` key. Every threshold lives in config, never as a literal in code.
- **Min history** is the number of years of data a rule needs. It is used to flag cases where data is insufficient.
- **Status:** ✅ decided · ⏳ pending a decision listed under Open Questions.

---

## 1. Stock Selection — Defensive Investor

Graham gives two rule sets:
- **Ch. 5:** four general rules.
- **Ch. 14:** seven stricter criteria.

✅ **Ch. 14's seven criteria define PASS.** Ch. 5's results are reported alongside as a secondary screen (Decision Q5).

Every criterion returns `(status, value, threshold)`, where `status` is one of:
- `PASS`
- `NEAR_MISS`: failed, but within `screen.near_miss_tolerance` of the threshold (Decision Q11, following Graham's own waivers on p. 355)
- `FAIL`
- `N/A`: the rule does not apply to this sector
- `INSUFFICIENT_DATA`

### 1A. Chapter 5 — "Rules for the Common-Stock Component" (secondary screen)

| ID | Rule | Exact threshold | Citation | Code mapping | Status |
|---|---|---|---|---|---|
| C5-1 | Adequate, not excessive diversification | Graham: min **10**, max about **30** issues | [G] Ch. 5, p. 114 | Superseded at portfolio level by P-1 (target 25) | ✅ |
| C5-2a | "Large" | **Market capitalization ≥ $10B** (Zweig's update, as written). Graham's original was $50M of assets or sales (1972 $). | [Z] p. 123 fn; [G] Ch. 5, p. 123 | `crit_c5_large()` · `ch5.min_market_cap: 10_000_000_000` | ✅ (Decision Q3) |
| C5-2b | "Prominent" | Ranks in the **first quarter or first third** by size within its industry group | [G] Ch. 5, p. 123 | `crit_c5_prominent()` · `ch5.prominence_quantile: 0.3334` (slightly above ⅓ so an exact first-third rank passes float comparison). Peer group = same SIC industry group (2-digit) in the data universe. **Side note printed in output:** Graham calls this "arbitrary" and says not to insist on it (p. 123). (Decision Q4) | ✅ |
| C5-2c | "Conservatively financed" | **Industrial:** common equity at book value ≥ **50%** of total capitalization, "including all bank debt." **Railroad or public utility:** ≥ **30%** | [G] Ch. 5, p. 122 | `crit_c5_conservative_financing()` = equity / (equity + total debt per D-6) · `ch5.min_equity_to_cap.industrial: 0.50`, `.utility: 0.30`. Railroads are screened as industrials (Decision Q12b). | ✅ |
| C5-3 | Long record of continuous dividends | Graham: payments "beginning at least in 1950." Zweig: at least 10 years; 20 years "would not be overly restrictive" | [G] Ch. 5, p. 115; [Z] p. 115 fn | `crit_c5_dividend_record()`: **rolling 20 years** of uninterrupted payments (same as C14-4) · `ch5.dividend_years: 20` · history: 20 yrs | ✅ (Decision Q6) |
| C5-4a | Price limit vs. long-run earnings | Price ≤ **25×** average EPS of the past **7** years | [G] Ch. 5, p. 115 | `crit_c5_pe_7yr()` · `ch5.max_pe_avg7: 25` · history: 7 yrs | ✅ |
| C5-4b | Price limit vs. recent earnings | Price ≤ **20×** EPS of the last **12 months** | [G] Ch. 5, p. 115 | `crit_c5_pe_ttm()` · `ch5.max_pe_ttm: 20` | ✅ |

### 1B. Chapter 14 — Seven Criteria (primary screen; summarized again Ch. 13, pp. 337–338)

| ID | Criterion | Exact threshold | Citation | Code mapping | Status |
|---|---|---|---|---|---|
| C14-1 | Adequate size | **Market value ≥ $2B** ("to exclude small companies"), Zweig's update, as written and not inflation-adjusted. Applies to all sectors. Graham's original was industrial sales ≥ $100M and utility total assets ≥ $50M (1971 $). | [Z] Commentary Ch. 14, p. 369; [G] Ch. 14, p. 348 | `crit_size()` · `ch14.min_market_cap: 2_000_000_000` | ✅ (Decision Q3) |
| C14-2a | Financial condition (industrial) | Current assets ≥ **2×** current liabilities | [G] Ch. 14, p. 348; [Z] p. 371 | `crit_current_ratio()` · `ch14.min_current_ratio: 2.0` | ✅ |
| C14-2b | Financial condition (industrial) | Long-term debt (per D-6) ≤ net current assets (working capital) | [G] Ch. 14, p. 348; [Z] p. 371 | `crit_debt_vs_working_capital()` · `ch14.max_ltdebt_to_ncav: 1.0` | ✅ |
| C14-2c | Financial condition (public utility) | Debt ≤ **2×** stock equity at book value. The current-ratio test does **not** apply to utilities. | [G] Ch. 14, pp. 348, 356 | `crit_utility_debt_to_equity()` · `ch14.max_debt_to_equity_utility: 2.0`. Returns `N/A` for C14-2a/2b on utilities. | ✅ |
| C14-3 | Earnings stability | "Some earnings for the common stock in each of the past ten years" | [G] Ch. 14, p. 348; [Z] p. 371 | `crit_earnings_stability()` = all(EPS > 0, last 10 FY) · `ch14.stability_years: 10` · history: 10 yrs | ✅ |
| C14-4 | Dividend record | Uninterrupted payments for at least the past **20** years | [G] Ch. 14, p. 348; [Z] p. 371 | `crit_dividend_record()` · `ch14.dividend_years: 20` · history: 20 yrs | ✅ |
| C14-5 | Earnings growth | EPS up at least **⅓** over 10 years, using **3-year averages** at the beginning and the end. EPS per D-7. | [G] Ch. 14, p. 348; method Ch. 12, p. 319; worked method [Z] p. 371 | `crit_earnings_growth()` = avg(EPS[t-2..t]) / avg(EPS[t-12..t-10]) − 1 ≥ 0.3333 · history: 13 yrs | ✅ |
| C14-6 | Moderate P/E | Price ≤ **15×** average EPS of the past **3** years | [G] Ch. 14, p. 349; [Z] p. 374 ("current price divided by average earnings over the past three years") | `crit_pe_3yr()` · `ch14.max_pe_avg3: 15` | ✅ |
| C14-7 | Moderate price-to-assets | Price ≤ **1.5×** book value last reported, **or** (P/E_3yr-avg × P/B) ≤ **22.5** | [G] Ch. 14, p. 349; [Z] pp. 374–375 | `crit_price_to_book()` · `ch14.max_pb: 1.5`, `ch14.max_pe_x_pb: 22.5`. P/E is the 3-year-average P/E (Decision Q7). Book value per D-5. | ✅ |

**Portfolio-level rules:**

| ID | Rule | Exact threshold | Citation | Code mapping | Status |
|---|---|---|---|---|---|
| P-1 | Number of holdings | Target **25**: the middle ground between Ch. 5's 10–30 and Ch. 20's "twenty or more." Warn if the list is below 20 or above 30. | [G] Ch. 5, p. 114; Ch. 20, p. 515 (Decision Q18) | `check_diversification(n)` · `portfolio.target_issues: 25`, `portfolio.warn_below: 20`, `portfolio.warn_above: 30` | ✅ |
| C14-P1 | Portfolio earnings yield vs. bonds | The portfolio's overall earnings/price ratio must be ≥ the current high-grade bond rate. Example: 7.5% → P/E ≤ 13.3. | [G] Ch. 14, p. 350; [Z] p. 350 fn (max P/E = 100 ÷ bond yield) | `check_portfolio_earnings_yield(holdings, bond_yield)`. Bond yield = Moody's Aaa (Decision Q14). | ✅ |

**Sector handling** (Decision Q12):

| Sector | Classification [EXT] | Tests applied |
|---|---|---|
| Industrial (default) | everything not listed below | all |
| Railroad | SIC 4011, 4013 | screened **as industrial** (Decision Q12b). [G] p. 362 note printed: "no compelling reason" to own them. |
| Public utility | SIC 4911–4949, 4961, 4971, 4991 | C14-2c instead of C14-2a/2b. C5-2c uses the 30% threshold. |
| Financial | SIC 6000–6799 | **C14-6, C14-7, and the Chapter 5 price tests C5-4a and C5-4b** (price vs. earnings, [G] p. 361). C14-1…C14-5, C5-2a/2b/2c and C5-3 → `N/A` (Decision Q12a). |

SIC ranges are in config (`sectors.*`). Source [EXT]: SEC, *Standard Industrial Classification (SIC) Code List*, https://www.sec.gov/search-filings/standard-industrial-classification-sic-code-list. EDGAR reports each filer's SIC code.

**Notes:**
- [G] Graham waived marginal misses (Table 14-3 notes b, c, p. 355). That is the basis for the `NEAR_MISS` status. Default `screen.near_miss_tolerance: 0.10` (within 10% of the threshold). This number is adjustable; the book gives none.
- [G] The 15× limit "might well result in a typical portfolio with an average multiplier of, say, 12 to 13" (p. 350). Reported, not enforced.
- [Z] Zweig notes that ⅓ growth is "a very low hurdle" and that 50% is "a bit less conservative" (p. 371). **Not implemented**: Graham's ⅓ is kept as the rule. Available as `ch14.min_growth` if you want to change it.
- [G] Gas pipelines are mostly excluded because they are "heavily bonded" (endnote 4, p. 583). C14-2c handles this naturally.

### 1C. Definitions

| ID | Definition | Source | Code mapping | Status |
|---|---|---|---|---|
| D-1 | EPS is **fully diluted** | [G] Ch. 12, p. 311 | Diluted EPS series | ✅ |
| D-2 | Special charges and credits are **included** in multi-year averages | [G] Ch. 12, p. 319 | Averages use reported diluted EPS | ✅ |
| D-3 | "Don't take a single year's earnings seriously" | [G] Ch. 12, p. 310 | `avg_eps(n)` helpers | ✅ |
| D-4 | Stability index (informational): the max EPS decline in any of the past 10 years vs. the average of the 3 preceding years | [G] Ch. 13, p. 333 | `stability_index()`, report only | ✅ |
| D-5 | **Book value**, as Graham writes it | [G] Ch. 14, p. 349 (Decision Q8) | P/B = market cap ÷ **total stockholders' equity as reported** (latest balance sheet). Zweig's tangible version ([Z] p. 198 fn: equity minus goodwill and intangibles) is used only in the informational flag C8-1. | ✅ (Decision Q8a) |
| D-6 | **Debt** includes long-term debt, the current portion of long-term debt, short-term borrowings, and lease liabilities. Total capitalization = equity + all of that debt. | [G] Ch. 5, p. 122 ("including all bank debt"); Ch. 14, p. 348 (Decision Q10) | `total_debt()` · `debt.include_current_portion: true`, `debt.include_short_term_borrowings: true`, `debt.include_lease_liabilities: true` | ✅ |
| D-7 | **EPS for the growth test (C14-5)**: use **diluted EPS from continuing operations**. This removes discontinued operations (and pre-2016 extraordinary items) but keeps unusual or infrequent "special" items, which Graham says belong in averages. If a year has no continuing-operations figure, use diluted EPS. | Graham allows "some compromise basis" but gives no formula ([G] Ch. 12, p. 319). In his own example he spread a special charge partly over earlier years (Table 12-1 note, p. 320). **[EXT]** FASB ASU 2015-01 (Subtopic 225-20): extraordinary items eliminated for fiscal years beginning after Dec 15, 2015; unusual or infrequent items stay within income from continuing operations. Summary: Deloitte, *Heads Up — FASB issues ASU on extraordinary items* (2015), https://www.iasplus.com/en/publications/us/heads-up/2015/asu2015-1. **[EXT]** CFA Institute, *Analyzing Income Statements* (CFA Program refresher reading, 2026), learning outcome on "the financial reporting treatment and analysis of non-recurring items," https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/analyzing-income-statements | `eps_for_growth()` = XBRL `IncomeLossFromContinuingOperationsPerDilutedShare`, falling back to `EarningsPerShareDiluted` (fallback is flagged in the output) | ✅ (Decision Q9) |

### 1D. Informational flag (Ch. 8)

| ID | Guidance | Threshold | Citation | Code mapping | Status |
|---|---|---|---|---|---|
| C8-1 | Concentrate on issues near tangible-asset value: "not more than one-third above that figure" | P/TBV ≤ 1.33 | [G] Ch. 8, pp. 199–200 | `info_near_tangible_book()`, **informational only**. Does not affect PASS. (Decision Q19) | ✅ |

---

## 2. Stock / Bond Allocation

| ID | Rule | Exact threshold | Citation | Code mapping | Status |
|---|---|---|---|---|---|
| A-1 | Range | Stocks **never < 25% nor > 75%** | [G] Ch. 4, p. 89; Ch. 1, pp. 22, 27 | `allocation.clamp()` · `allocation.min_stock: 0.25`, `allocation.max_stock: 0.75` | ✅ |
| A-2 | Default | **50–50** | [G] Ch. 4, pp. 89–90 | `allocation.default_stock: 0.50` | ✅ |
| A-3 | **Rebalancing** | **Every six months**, back to the target, on easy-to-remember dates ("New Year's and the Fourth of July"). The question each time: "Do I now own more of this asset than my plan calls for?" | [Z] Commentary Ch. 4, pp. 104–105 (Decision Q17). Graham's alternative, a ±5% trigger with 1/11 transfers (Ch. 4, p. 90; Ch. 1, p. 22), is **not used**. | `rebalance_signal(as_of, stock_value, bond_value, target)` → trade amount on scheduled dates · `allocation.rebalance_dates: ["01-01", "07-04"]` | ✅ |
| A-4 | Going above 50% | Only with "strong confidence" and the ability to view a 1969–70-type decline "with equanimity." Up to 75% only if "almost certain [he] is not buying at too high a level." | [G] Ch. 4, p. 90; Ch. 5, p. 119 | `investor.confident_above_50` (bool) | ✅ |
| A-5 | Varying with the market level | Toward 25% when "dangerously high," toward 75% at "bargain price" levels | [G] Ch. 4, p. 89; Ch. 1, p. 22 | Driven by `market_level` (Section 4C) | ✅ (Decision Q13) |
| A-6 | New savings follow the allocation | "Invested in about the same proportions as the total fund" | [G] Ch. 5, p. 120 | `dca.split_by_allocation: true` | ✅ |
| A-7 | Never all-bond | Cannot be without "an appreciable proportion of common stocks" | [G] Ch. 5, p. 114; Ch. 2, pp. 56–57 | A-1 floor | ✅ |

- [Z] "Why not 100% stocks?" (p. 105) allows 100% stocks for a tiny minority. **Not implemented**: the spec and Graham fix the range at 25–75%.
- Bond selection (high-grade only, Aaa/Aa/A, no junk; pp. 92–96) is **out of scope**.

---

## 3. Dollar-Cost Averaging

| ID | Rule | Exact threshold | Citation | Code mapping | Status |
|---|---|---|---|---|---|
| DCA-1 | Definition | The same dollar amount each period | [G] Ch. 1, p. 29; Ch. 5, p. 118 | `dca.schedule()` · `dca.amount`, `dca.period: monthly` (Decision Q16) | ✅ |
| DCA-2 | Horizon | Results matter "after 20 or more years" | [G] Ch. 5, p. 118 | `dca.horizon_years: 20` | ✅ |
| DCA-3 | Split by allocation | Stock $ = amount × target stock %. Bond $ = the remainder. | [G] Ch. 5, p. 120 | per period | ✅ |
| DCA-4 | Existing plan at a dangerous market level | May "continue… unchanged" **or** "suspend… until… no longer dangerous" | [G] Ch. 3, p. 75 (reaffirmed p. 79) | `dca.on_high_market: continue` (default, per DCA-6). `suspend` is available in config. | ✅ (Decision Q13) |
| DCA-5 | New plan at a dangerous market level | "Advise rather strongly against the initiation of a new dollar-averaging plan" | [G] Ch. 3, p. 75 (reaffirmed p. 79) | New plan + `HIGH` → output "deferred" | ✅ |
| DCA-6 | A plan begun at a reasonable level | The possible exception to needing attention to market levels | [G] Ch. 8, p. 189 + endnote 1, p. 581 | Supports DCA-4 "continue" | ✅ |

---

## 4. When the Market Is at a High Level

### 4A. What the book gives us

| ID | Indicator | Numeric? | Citation |
|---|---|---|---|
| M-1 | Features of past bull-market highs: historically high prices, high P/E, low dividend yields vs. bond yields, heavy margin speculation, many poor-quality new issues | No | [G] Ch. 8, p. 193 |
| M-2 | Graham's own test: market P/E on 3-year average earnings, the earnings-yield/bond-yield ratio, and the dividend-yield/bond-yield ratio | Data points only (table below) | [G] Ch. 3, pp. 76–78, Table 3-3 |
| M-3 | Hold 25% stocks until the index dividend yield ≥ **⅔** of the bond yield, then move to 50–50 ("cold-blooded weigher of the odds") | **Yes: ⅔** | [G] Ch. 4, p. 91 |
| M-5 | Margin of safety for stocks: E/P "considerably above" the bond rate. 9% vs. 4% was adequate; 8.33% vs. 7.5% was "too small"; no excess = "no margin of safety." | Examples | [G] Ch. 20, pp. 514–516; [Z] p. 515 fn (Graham's 1972 lecture) |
| M-12 | **Shiller 10-year P/E** (S&P 500 price ÷ 10-year average inflation-adjusted earnings): "well above 20" → poor subsequent returns; "well below 10" → "handsome gains." 22.8 in early 2003 was "still in the danger zone." | **Yes: 20 / 10** | [Z] Commentary Ch. 3, pp. 85–86 (data source cited there: Shiller, Yale) |

Graham's own verdicts (Table 3-3):

| Year analysed | P/E (3-yr avg EPS) | Earnings yield / bond yield | Dividend yield / bond yield | Verdict | Citation |
|---|---|---|---|---|---|
| 1948 | 9.2 | 3.96 | 2.1 | "not too high" | pp. 72, 77 |
| 1953 | 10.2 | 3.20 | 1.8 | favorable | pp. 72–73, 77 |
| 1958 | 17.6 | 1.41 | 0.80 | "dangerous" | pp. 73, 77 |
| 1963 | 20.7 | 1.10 | 0.70 | "too high" | pp. 74–77 |
| 1971 | 18.1 | 0.72 | 0.41 | "unattractive" | pp. 77–78 |

### 4B. Actions when the market is HIGH

| ID | Action | Citation | Code mapping |
|---|---|---|---|
| M-4 | (1) No borrowing to buy or hold securities. (2) No increase in the stock proportion. (3) Reduce stocks to a **maximum of 50%**. | [G] Ch. 3, p. 75 (reaffirmed p. 79) | `HIGH` → target = min(target, `market.high_max_stock: 0.50`), flags `no_margin`, `no_increase_in_stock_pct` |
| M-6 | Below 50% only if "disquieted," down to "say, 25%" | [G] Ch. 4, p. 90 | `HIGH` + `investor.disquieted` → 25% |
| M-8 | Otherwise buy whenever money is available. Waiting for bear-market lows is "unrealistic." | [G] Ch. 8, pp. 194, 206 | `NORMAL` → DCA proceeds |
| M-9 | No forecasting. Pricing only. | [G] Ch. 8, pp. 189–190 | Valuation inputs only. No momentum or trend logic. |
| M-10 | "Never buy a stock immediately after a substantial rise or sell one immediately after a substantial drop." | [G] Ch. 8, p. 206 | README guidance |
| M-11 | Toward 75% at bargain levels of a protracted bear market | [G] Ch. 4, p. 89 | `LOW` → up to 75% if `investor.confident_above_50` |

**Tension noted:** [Z] says to change target percentages "only as your life circumstances change" (p. 104). Graham varies the target with the market level (pp. 75, 89–91). Decision Q13 follows Graham's market-level adjustment, with the trigger below.

### 4C. Market-level trigger (Decision Q13)

| State | Condition | Citation | Target stock % | DCA |
|---|---|---|---|---|
| `HIGH` | Shiller CAPE > **20** **AND** S&P 500 earnings yield < Moody's Aaa yield | [Z] Commentary Ch. 3, pp. 85–86 (CAPE "danger zone"); [G] Ch. 20, pp. 515–516 and Ch. 14, p. 350 (no margin of safety when stock earnings yield ≤ bond rate) | min(target, **50%**) (M-4). **25%** if `investor.disquieted` (M-6). | Existing plan: **continue** (DCA-4, DCA-6). New plan: **deferred** (DCA-5). |
| `LOW` | Shiller CAPE < **10** | [Z] p. 86 ("well below 10… handsome gains"); [G] Ch. 4, p. 89 | up to **75%** if `investor.confident_above_50`, else 50% (A-4, M-11) | proceed |
| `NORMAL` | otherwise | [G] Ch. 4, pp. 89–90; Ch. 8, p. 206 | **50%** (A-2) | proceed |

- Config keys: `market.cape_high: 20`, `market.cape_low: 10`, `market.require_ey_below_bond_for_high: true`. All targets are clamped to 25–75% (A-1).
- Inputs: S&P 500 (Decision Q15) CAPE, earnings yield and dividend yield; Moody's Aaa yield (Decision Q14). Every input and ratio is printed in the output.
- Graham's ⅔ dividend-yield rule (M-3) and the Table 3-3 ratios are **reported for information**. They do not change the state.

---

## 5. Margin of Safety (Ch. 20)

| ID | Principle | Citation | Code mapping |
|---|---|---|---|
| MS-1 | "MARGIN OF SAFETY" is the central concept | [G] p. 512 | CLAUDE.md / README |
| MS-2 | For stocks: earning power "considerably above the going rate for bonds" | [G] p. 514 | C14-P1, M-5 |
| MS-3 | "Always dependent on the price paid" | [G] p. 517 | C5-4, C14-6, C14-7 |
| MS-4 | Estimates must "err… on the side of understatement" | [G] p. 517 | Historical figures only; no forecasts |
| MS-5 | Test earnings over years "including… subnormal business" | [G] p. 516 | C14-3 |
| MS-6 | Diversification is the companion: "twenty or more" stocks | [G] pp. 515, 518 | P-1 |
| MS-7 | Must be "demonstrated by figures" | [G] p. 520 | Every output row shows its values |
| MS-8 | Bargains at ≤ ⅔ of value are for the enterprising investor | [G] p. 520 | Not implemented |

---

## 6. Data Needs per Rule

Sources were verified live on 2026-10-26.

| Rule(s) | Data | Min history | Source |
|---|---|---|---|
| C14-1, C5-2a, C14-6/7 price | Latest share price × shares outstanding | current | **Alpaca market-data API** (`data.alpaca.markets/v2/stocks/snapshots`, IEX feed). Read-only. The Alpaca trading API is never used. Shares come from EDGAR (`dei:EntityCommonStockSharesOutstanding`). |
| C14-2, C5-2c, D-5, D-6 | Balance sheet | latest | SEC EDGAR XBRL company facts |
| C14-3, C5-4 | Diluted EPS | 10 yrs | SEC EDGAR XBRL |
| C14-5 | Diluted EPS from continuing operations | 13 yrs | SEC EDGAR XBRL |
| C14-4, C5-3 | Dividends per year | **20 yrs** | **Alpha Vantage `DIVIDENDS`**: history from 1999 (verified for KO). Free key limited to about 25 calls per day, so results are cached. Rows needing years before coverage → `INSUFFICIENT_DATA`. |
| Sector, C5-2b | SIC code, revenue | latest | SEC EDGAR submissions API + XBRL |
| Market level | Shiller CAPE, S&P 500 price, earnings, dividends | current | Shiller `ie_data.xls`, linked from shillerdata.com (cited [Z] p. 86; the old Yale copy stops in 2023) |
| Bond yield | Moody's Aaa corporate yield | current | **FRED API**, series `AAA` (Decision Q14) |

---|---|---|---|
| C14-1, C5-2a | Market cap | current | Price × shares outstanding (EDGAR shares + a price feed) |
| C14-2, C5-2c, D-6 | Balance sheet | latest | EDGAR XBRL |
| C14-3 | Diluted EPS | 10 yrs | EDGAR XBRL |
| C14-5 | Diluted EPS from continuing operations | 13 yrs | EDGAR XBRL |
| C14-4 | Dividends per year | **20 yrs** | EDGAR XBRL (≈2009+) → **insufficient**. Reported as `INSUFFICIENT_DATA` with the years verified. |
| C14-6, C14-7 | Price, EPS, book value | 3 yrs | EDGAR + price feed |
| Sector | SIC code | — | EDGAR submissions API |
| Market level | Shiller CAPE, S&P 500 E/P and dividend yield | current | Shiller data (cited [Z] p. 86) |
| Bond yield | Moody's Aaa corporate yield | current | FRED series `AAA` (Decision Q14) |

---

## Decisions Log (from AnswerToQuestions.md)

| Q | Decision |
|---|---|
| 1 | Fourth Revised Edition is the authority |
| 2 | Zweig commentary counts as the book |
| 3 | Size = Zweig's market-cap figures as written: $2B (Ch. 14), $10B (Ch. 5). Not inflation-adjusted. |
| 4 | Implement "prominent," with a side note |
| 5 | Ch. 14 defines PASS. Ch. 5 is a secondary screen. |
| 6 | Ch. 5 dividends: rolling 20 years |
| 7 | 22.5 test uses the 3-year-average P/E |
| 8 / 8a | Book value = total stockholders' equity as reported |
| 9 | Outside formula allowed → D-7 |
| 10 | Debt includes the current portion, short-term borrowings, and leases |
| 11 | Report NEAR_MISS (default tolerance 10%) |
| 12 | Financials: N/A for non-price tests. Railroads screened as industrials. Classified by SIC. |
| 13 | Market HIGH = CAPE > 20 AND E/P < Aaa yield. LOW = CAPE < 10. Existing DCA continues; a new DCA is deferred when HIGH. |
| 14 | Moody's Aaa |
| 15 | S&P 500 |
| 16 | Monthly DCA |
| 17 | Zweig's six-month rebalancing |
| 18 | Target 25 holdings |
| 19 | P/TBV ≤ 1.33 is informational |
| 20 | Rename the folder to `graham-screener`, done by the user after this session |

## Open Questions

None. All questions are resolved (see the Decisions Log).
