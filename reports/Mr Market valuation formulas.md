# Use Graham's book formulas to judge Mr. Market

**This report is a proposal. We did not change code, config, or RULES.md.** Graham's own book gives the best formulas to test the price that Mr. Market offers. These formulas are price-to-book, the 22.5 product (also called the Graham Number), price-to-tangible-book, net-current-asset value (NCAV), earnings yield against the Aaa bond yield, and the growth formula V = EPS × (8.5 + 2g). The project already uses four of these tests, fully or partly, and all four agree with the book. The book has no stated rule for NCAV, the growth formula, or the enterprising 120% net-tangible-asset test. Academic papers cite other formulas more often: book-to-market (Fama-French), the Altman Z-Score, and the Ohlson O-Score. These formulas are not in `refs/`, so each needs an [EXT] tag and a decision from you. We propose 13 back-end changes in priority order. All new metrics are information-only, so none changes PASS or FAIL. Before you add new formulas, fix six defects in the current project. The defects include a misnamed config key, a broken duplicate table in RULES.md, and two NCAV traps.

## Five book formulas test the price against the business

Graham's 1973 text (4th revised edition, the project authority per Decision Q1) gives five price tests with exact pages. We examined each page in the local PDF (`refs/The Intelligent Investor - BENJAMIN GRAHAM.pdf`, printed page = PDF page − 14). The table shows the formula, the page, and the status in the project.

| Formula | Math | Book source | Project status |
|---|---|---|---|
| Moderate P/E | P ≤ 15 × EPS̄₃ (3-year average EPS) | [G] Ch. 14, p. 349 | Implemented (C14-6) |
| 22.5 product | P/B ≤ 1.5, or (P/EPS̄₃) × (P/BVPS) ≤ 22.5 | [G] Ch. 14, p. 349 | Implemented (C14-7) as a test only |
| Graham Number (derived) | GN = √(22.5 × EPS̄₃ × BVPS) | Algebra of p. 349, not Graham's own formula | Not output |
| Price to tangible book | P / TBVPS ≤ 1.33; TBVPS = (equity − goodwill − intangibles) / shares | [G] Ch. 8, pp. 199–200; [Z] p. 198 fn | Implemented (C8-1, information) |
| Net-current-asset value | NCAV = current assets − all liabilities − preferred stock; buy if P < NCAV per share | [G] Intro p. 33; Ch. 7 p. 169; Ch. 15 pp. 390–391 | Not implemented |
| Earnings yield vs bonds | EPS̄₃ / P ≥ Aaa yield (portfolio); "considerably above" for margin of safety | [G] Ch. 14 p. 350; Ch. 20 pp. 514–516 | Implemented at portfolio and market level (C14-P1, M-5) |
| Growth formula | V = EPS × (8.5 + 2g), g = expected growth for 7 to 10 years | [G] Ch. 11, p. 295; Table 11-4 p. 296; endnote 7 p. 585 | Not implemented |
| Enterprising asset test | P < 1.2 × net tangible assets | [G] Ch. 15, p. 386 | Not implemented |

The 22.5 rule is the core of the Graham Number. Graham wrote that the product "should not exceed 22.5" and that it "corresponds to 15 times earnings and 1½ times book value" ([Local PDF, p. 349](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)). **Graham never wrote the square-root form.** Wikipedia also states that Graham gave no specific equation for the number ([Wikipedia: Graham number](https://en.wikipedia.org/wiki/Graham_number)). Retail calculators often use TTM EPS, but Decision Q7 requires the 3-year average ([Investing.com](https://www.investing.com/academy/analysis/benjamin-graham-number-definition)). Thus a project Graham Number must use EPS̄₃ and total book value (D-5).

Tangible book value has a formula only in Zweig's footnote. The footnote tells you to subtract goodwill, trademarks and other intangibles from total equity. Then divide by the fully diluted shares ([Local PDF, p. 198 fn](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)). Graham's limit is "not more than one-third above" tangible-asset value (pp. 199–200). The project already computes P/TBV in `src/metrics.py:59-67`, but it does not output TBV per share.

NCAV is Graham's strictest test. He describes a stock that sells for less than its net working capital "after deducting all prior obligations," so the buyer pays nothing for fixed assets (p. 169). Page 391 repeats the definition: "after deducting all prior claims, and counting as zero the fixed and other assets." Graham's 1976 FAJ interview gives the same rule: deduct "all liabilities in full from the current assets" ([A Conversation with Benjamin Graham, FAJ 1976, bylo.org transcript](https://bylo.org/bgraham76.html)).

The growth formula is in the 1973 text, but it has a warning. The text reads "Value = Current (Normal) Earnings × (8.5 plus twice the expected annual growth rate)" (p. 295). Endnote 7 (p. 585) says the formula does not give the "true value" of a growth stock. The 1974 version adds a bond-yield factor, V = EPS × (8.5 + 2g) × 4.4 / Y. **This version is not in `refs/`** ([Wikipedia: Benjamin Graham formula](https://en.wikipedia.org/wiki/Benjamin_Graham_formula)). Morris (1976) confirms that Graham added an interest-rate factor in September 1974 ([Morris, FAJ 1976](https://rpc.cfainstitute.org/research/financial-analysts-journal/1976/a-proposed-revision-of-benjamin-grahams-1974-valuation-formula)).

## Academics cite other formulas more, but refs/ does not contain them

Crossref citation counts give a ranking of the academic formulas. Google Scholar blocked automated access, so the counts are lower than Scholar counts. Fama and French (1993) has **21,207** Crossref citations for the HML book-to-market factor ([DOI](https://doi.org/10.1016/0304-405X(93)90023-5)). Altman (1968) has **12,593** for the Z-Score ([DOI](https://doi.org/10.1111/j.1540-6261.1968.tb00843.x)). Ohlson (1980) has 4,294 for the O-Score ([DOI](https://doi.org/10.2307/2490395)). Novy-Marx (2013) has 1,779 for gross profitability ([DOI](https://doi.org/10.1016/j.jfineco.2013.01.003)). Basu (1977) has 1,087 for E/P ([DOI](https://doi.org/10.1111/j.1540-6261.1977.tb01979.x)). Piotroski (2000) has 869 for the F-Score ([DOI](https://doi.org/10.2307/2672906)).

Among Graham's own rules, academics test NCAV most. Oppenheimer (1986) bought stocks at or below 2/3 of NCAV from 1970 to 1983. These stocks did better than the market ([CFA Institute](https://rpc.cfainstitute.org/research/financial-analysts-journal/1986/ben-grahams-net-current-asset-values-a-performance-update)). Alpha Architect cautions that the study was manual and that one table can show arithmetic means ([Alpha Architect](https://alphaarchitect.com/an-analysis-of-benjamin-grahams-net-current-asset-values-a-performance-update/)). Vu (1988) also tested the NCAV rule ([IDEAS/RePEc](https://ideas.repec.org/a/bla/finrev/v23y1988i2p215-25.html)), but we did not read its results.

Out-of-sample evidence is weaker than the citation counts show. Hou, Xue and Zhang found that 65% of 452 anomalies fail at |t| ≥ 1.96 with NYSE breakpoints and value weights ([IDEAS/RePEc](https://ideas.repec.org/a/oup/rfinst/v33y2020i5p2019-2133..html)). The value premium was smaller in 1991–2019 than in 1963–1991 ([Alpha Architect](https://alphaarchitect.com/is-the-value-premium-smaller-than-we-thought/)). Gross profitability predicts returns about as well as B/M, and it also works in 19 developed markets ([NBER w15940](https://www.nber.org/papers/W15940); [Alpha Architect](https://alphaarchitect.com/2018/10/the-profitability-factor-international-evidence/)). **The best support is for value plus a quality filter, not for one ratio alone.**

Most of these scores need only EDGAR XBRL facts and a price. E/P, B/M, Altman Z'', gross profitability and EBIT/EV fit the current data model with a few new tags. Ohlson O needs a GNP price-level index ([arXiv 2606.05623](https://arxiv.org/pdf/2606.05623)), so it needs a new data source. Residual-income and DCF models need forecasts and a cost of equity. MS-4 (p. 517) and M-9 (pp. 189–190) prohibit forecasts. Thus we do not propose these models. We also do not propose the Beneish M-Score, because six of its eight weights are UNVERIFIED. Its cutoff also differs between sources: −1.78 in the academic work and −2.22 on practitioner sites ([CFA Institute blog](https://blogs.cfainstitute.org/investor/2013/07/29/detetecting-earnings-manipulation-and-fraud-a-light-tutorial-on-probit-analysis); [Investing.com](https://investing.com/academy/analysis/beneish-m-score-definition)).

## The 2/3 NCAV rule and the growth formula need your decision

The "buy at 2/3 of NCAV" rule is the most-quoted net-net rule. But the 1973 text does not give it as a rule for the reader. We read the PDF and found three "two-thirds" passages. Page 381 describes Graham-Newman's past practice: "Our purchases were made typically at two-thirds or less of such stripped-down asset value." Page 390 asks for "asset values of at least two-thirds the market price," which is a much looser test. Page 520 gives 2/3 of general "indicated value," not of NCAV. **The rule for the reader on pp. 390–391 is P < NCAV, with no 2/3 factor.** This report corrects one research note: the 1973 text does contain a 2/3 figure for NCAV, but only as history (p. 381). The 1976 interview also uses only "below net-current-asset value" ([bylo.org](https://bylo.org/bgraham76.html)). The exact primary source for "2/3 of NCAV" as a rule is UNVERIFIED.

The growth formula conflicts with two current rules. Graham's g is the "expected" growth rate for seven to ten years (p. 295). MS-4 says "Historical figures only; no forecasts," and M-9 says "No forecasting. Pricing only." Thus the project can use only a historical EPS growth rate. This is a deviation from p. 295, and you must approve it. Endnote 7 also limits the trust in the result. Thus we propose that the growth value is information-only and off by default.

## Six defects need a fix before new formulas go in

We found six defects in the current project. None changes a result today, but each one can cause an error when you add NCAV or other formulas.

The first defect is the key `ch14.max_ltdebt_to_ncav` (`config.yaml:10`). It names NCAV, but C14-2b compares debt to working capital (current assets − current liabilities). Three files use the key: `config.yaml:10`, `src/screener.py:77`, and `src/web.py:32`. RULES.md:52 also shows it. When an NCAV rule comes in, this name will mislead the reader.

The second defect is a broken duplicate table at `RULES.md:213-222`. It starts with `---|---|---|---|` and has no header row. Its C14-4 row says that dividends come from "EDGAR XBRL (≈2009+) → insufficient." This conflicts with the Alpha Vantage row at line 208.

The third defect is three docstrings without a page number, which is against CLAUDE.md. `market_cap` says only "C14-1:" (`src/metrics.py:14`). `working_capital` says only "C14-2b:" (`src/metrics.py:38`). `eps_for_growth` says only "D-7:" (`src/metrics.py:71`). RULES.md gives the pages: C14-1 is [Z] p. 369 and [G] p. 348. C14-2b is [G] p. 348. D-7 is [G] p. 319 plus [EXT] FASB ASU 2015-01. No test enforces the docstring rule.

The fourth defect is a conflict in the NCAV definition. Table 14-2 (p. 353) and C14-2b use "net current assets" for current assets minus current liabilities. Chapters 7 and 15 and the Introduction use "net-current-asset value" after all prior claims. RULES.md has no definition that keeps the two apart.

The fifth defect is the 2/3 risk from the previous section. A future NCAV rule must not cite the 2/3 factor as a 1973 rule for the reader. Page 381 is history only, so the rule needs an [EXT] source.

The sixth defect is the growth formula conflict with MS-4 and M-9, also from the previous section. Any growth value must be tagged as a deviation, and it must have an Open Question.

## Proposed back-end changes, in priority order

**This is a proposal only. We did not change code.** Each change follows the project rules. Every new function docstring cites the rule ID and page. All thresholds and coefficients go in `config.yaml`. Items that are not in `refs/` get an [EXT] tag and a new Open Question in RULES.md. No change touches the Alpaca client. The client stays on `https://data.alpaca.markets` snapshots only, with no broker, order, position or account route. No change prints or logs `.env` values.

All changes use the existing information slot `ScreenRow.info`, the same as C8-1 (Decision Q19). **No proposed change alters PASS or FAIL**, because Decision Q5 says Ch. 14 alone defines PASS. `write_screen_csv` builds its columns from `row.info`, so new information items appear in the CSV automatically (`src/cli.py:42-57`). Rule IDs below are proposals, and you can rename them.

### Summary table

| # | Priority | Proposed rule ID | What | Source | Effect |
|---|---|---|---|---|---|
| 1 | P0 | (fix) C14-2b | Rename `max_ltdebt_to_ncav` | [G] p. 348 | No result change |
| 2 | P0 | (fix) §6 | Delete `RULES.md:213-222` | — | Documentation only |
| 3 | P0 | (fix) C14-1, C14-2b, D-7 | Add pages to three docstrings; add a docstring test | RULES.md rows | No result change |
| 4 | P0 | D-8 | Define NCAV apart from working capital | [G] pp. 33, 169, 391 | Documentation only |
| 5 | P1 | C14-7G | Graham Number and P/GN | [G] p. 349 (derived) | Information |
| 6 | P1 | C8-2 | TBV per share | [Z] p. 198 fn | Information |
| 7 | P1 | C14-P1s | Per-stock earnings yield ÷ Aaa | [G] pp. 350, 514–516 | Information |
| 8 | P1 | C15-1 | NCAV per share and P/NCAV < 1 | [G] pp. 33, 169, 390–391 | Information |
| 9 | P2 | C15-2 | P/NTA < 1.2 (enterprising) | [G] p. 386 | Information |
| 10 | P2 | C11-1 | Growth value V = EPS̄₃ × (8.5 + 2g), historical g | [G] p. 295; endnote 7 p. 585 | Information, off by default |
| 11 | P3 | EXT-1 / EXT-2 | 4.4/Y variant; 2/3 NCAV discount | [EXT] Wikipedia, Morris 1976; Oppenheimer 1986; [G] p. 381 history | Information, only if you approve |
| 12 | P3 | EXT-3 / EXT-4 | Altman Z'' red flag; gross profitability GP/A | [EXT] Altman 1968; Novy-Marx 2013 | Information, only if you approve |
| 13 | P4 | EXT-5 / EXT-6 | Piotroski F-Score; EBIT/EV | [EXT] Piotroski 2000; Greenblatt | Information, only if you approve |

### Details for each change

1. **Rename the misnamed key (C14-2b, p. 348).** Formula: none (rename only). Change `ch14.max_ltdebt_to_ncav` to `ch14.max_debt_to_working_capital`. Keep the value 1.0. Files: `config.yaml:10`, `src/screener.py:77`, `src/web.py:32`, `RULES.md:52`, and any test that reads the key (`tests/test_config.py`, `tests/test_screener_ch14.py`, `tests/test_web.py`). New XBRL tags: none. Effect: no PASS/FAIL change.

2. **Delete the broken duplicate table (RULES.md §6).** Remove `RULES.md:213-222`. Keep the correct table at lines 200–211. Files: `RULES.md`. Effect: documentation only.

3. **Add pages to three docstrings.** Use "C14-1, [Z] p. 369; [G] p. 348" for `market_cap`. Use "C14-2b, p. 348" for `working_capital`. Use "D-7, [G] p. 319; [EXT] FASB ASU 2015-01" for `eps_for_growth`. Also add a docstring to `_tol`. Add a test that reads each public function in `src/` and makes sure that its docstring has a rule ID and "p." or "[EXT]". Files: `src/metrics.py`, `src/screener.py`, new `tests/test_docstrings.py`. Effect: no result change.

4. **Add definition D-8, net-current-asset value (pp. 33, 169, 391).** Formula: NCAV = AssetsCurrent − Liabilities − PreferredStockValue. Write in D-8 that NCAV is not the "net current assets" of C14-2b (p. 353). Files: `RULES.md` (Definitions). Effect: documentation only.

5. **C14-7G, Graham Number (derived from p. 349).** Formula: GN = √(K × EPS̄₃ × BVPS), with BVPS = equity ÷ shares and K = `ch14.max_pe_x_pb`. Output GN and P/GN. If EPS̄₃ ≤ 0 or equity ≤ 0, return INSUFFICIENT_DATA or N/A with a note. Config: reuse `ch14.max_pe_x_pb` (22.5); add `info.graham_number_max_ratio: 1.0`. XBRL tags: none. Files: `src/metrics.py` (`graham_number`), `src/screener.py` (`info_graham_number`, add to `screen_company` info list), `RULES.md` (new row, "derived, not Graham's own formula"), `src/web.py` `_LIMITS`, `web/app.js` (label and explanation), `tests/test_metrics.py`, `tests/test_screener_ch14.py`, `tests/test_web.py`. Effect: information only. P/GN ≤ 1 is the same as the 22.5 branch of C14-7, so it cannot add a new PASS.

6. **C8-2, tangible book value per share ([Z] p. 198 fn).** Formula: TBVPS = (StockholdersEquity − Goodwill − IntangibleAssetsNetExcludingGoodwill) ÷ shares. Show it next to C8-1. Config: none (display only). XBRL tags: none. Files: `src/metrics.py` (split `p_tbv` into `tbv_per_share` and `p_tbv`), `src/screener.py`, `RULES.md`, `web/app.js`, `tests/test_metrics.py`. Effect: information only.

7. **C14-P1s, per-stock earnings yield against Aaa (pp. 350, 514–516).** Formula: EY = EPS̄₃ ÷ P; ratio = EY ÷ Y, with Y = FRED `AAA`. Config: `ch14.min_ey_to_bond: 1.0`. XBRL tags: none. Files: `src/screener.py` (`screen_company` needs the Aaa yield from `MarketInputs`), `src/cli.py` and `src/web.py` (load the market inputs before the screen), `src/web.py` `_LIMITS`, `web/app.js`, `RULES.md`, `tests/test_screener_portfolio.py`, `tests/test_cli.py`. Effect: information only. C14-P1 stays the portfolio-level rule.

8. **C15-1, NCAV per share and P/NCAV (pp. 33, 169, 390–391; Table 15-2).** Formula: NCAVPS = (AssetsCurrent − Liabilities − PreferredStockValue) ÷ shares; flag if P < `ch15.max_price_to_ncav` × NCAVPS. Config: `ch15.max_price_to_ncav: 1.0`. New XBRL tags: `Liabilities`, `PreferredStockValue`; fallback for liabilities = `LiabilitiesAndStockholdersEquity` − `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest`, with a note. If `PreferredStockValue` is absent, use 0 and add a note. If NCAV ≤ 0, report N/A with a note. Sector: N/A for financials (Decision Q12). Files: `src/data/edgar.py` (tag lists and `company_fields`), `src/data/models.py` (`total_liabilities`, `preferred_stock`), `src/metrics.py` (`ncav`, `ncav_per_share`), `src/screener.py` (`info_ncav`), `RULES.md` (C15-1 row, D-8, Data Needs row), `src/web.py` `_LIMITS`, `web/app.js`, `tests/test_edgar.py`, `tests/test_metrics.py`, `tests/fixtures/edgar_companyfacts_min.json`. Effect: information only. MS-8 (p. 520) can then link to C15-1.

9. **C15-2, enterprising asset test (p. 386).** Formula: P/NTA < 1.2, with NTA = equity − goodwill − intangibles. Config: `ch15.max_p_nta: 1.2`. XBRL tags: none (reuse C8-1 inputs). Files: `src/screener.py`, `RULES.md` (mark "enterprising investor, not defensive"), `src/web.py` `_LIMITS`, `web/app.js`, `tests/test_screener_ch14.py`. Effect: information only. C15-2 is looser than C8-1, so you can choose to skip it (Open Question 5).

10. **C11-1, Graham growth value (p. 295; Table 11-4 p. 296; endnote 7 p. 585).** Formula: V = EPS̄₃ × (a + b × g), with a = `ch11.base_pe`, b = `ch11.growth_coeff`. Use g as the annual percent growth of the 3-year-average D-7 EPS over `ch11.growth_years`. Use a historical figure, not a forecast. Output V and P/V. Config: `ch11.enabled: false`, `ch11.base_pe: 8.5`, `ch11.growth_coeff: 2.0`, `ch11.growth_years: 10`. XBRL tags: none. Files: `src/metrics.py` (`eps_cagr`, `graham_growth_value`), `src/screener.py`, `RULES.md` (C11-1 row tagged "deviation: historical g, per MS-4 and M-9"; Open Question), `web/app.js` (show the endnote 7 warning), `tests/test_metrics.py` (check Table 11-4: g = 5 gives 18.5). Effect: information only, off by default.

11. **EXT-1, 1974 bond-yield variant, and EXT-2, 2/3 NCAV discount.** EXT-1 formula: V = EPS̄₃ × (8.5 + 2g) × Y₀ ÷ Y, with Y₀ = `ext.graham1974.base_bond_yield: 0.044` and Y = FRED `AAA`. Source: [EXT] Wikipedia and Morris 1976; the page is UNVERIFIED. EXT-2 formula: flag if P ≤ `ext.ncav.max_price_to_ncav: 0.6667` × NCAVPS. Source: [EXT] Oppenheimer 1986. You can also cite [G] p. 381 as Graham-Newman history. XBRL tags: none beyond change 8. Files: `config.yaml`, `src/metrics.py`, `src/screener.py`, `RULES.md` (two [EXT] rows and two Open Questions), `src/web.py` `_LIMITS`, `web/app.js`, tests. Effect: information only. Do this change only after your approval.

12. **EXT-3, Altman Z'' red flag, and EXT-4, gross profitability.** EXT-3 formula: Z'' = c₁X₁ + c₂X₂ + c₃X₃ + c₄X₄, with X₁ = working capital ÷ assets, X₂ = retained earnings ÷ assets, X₃ = EBIT ÷ assets, and X₄ = book equity ÷ liabilities. Config: `ext.altman_z2.coefficients: [6.56, 3.26, 6.72, 1.05]`, `ext.altman_z2.safe: 2.6`, `ext.altman_z2.distress: 1.1`. These coefficients come from secondary sources and are UNVERIFIED against Altman's original paper. EXT-4 formula: GP/A = (Revenues − CostOfRevenue) ÷ Assets, or GrossProfit ÷ Assets. It has no threshold, so it is display only. New XBRL tags: `Assets`, `RetainedEarningsAccumulatedDeficit`, `OperatingIncomeLoss`, `GrossProfit`, `CostOfRevenue`, and `Liabilities` from change 8. Sector: N/A for financials. Files: `src/data/edgar.py`, `src/data/models.py`, `src/metrics.py`, `src/screener.py`, `config.yaml`, `RULES.md`, `src/web.py` `_LIMITS`, `web/app.js`, `tests/test_edgar.py`, `tests/test_metrics.py`, fixtures. Effect: information only.

13. **EXT-5, Piotroski F-Score, and EXT-6, EBIT/EV.** EXT-5 is the sum of nine binary signals. Config: `ext.piotroski.high: 8`, `ext.piotroski.low: 1`. The signal definitions are UNVERIFIED against the original paper. EXT-5 needs balance-sheet values at two fiscal-year ends, so add a new `_instant_at(fy)` helper to `src/data/edgar.py`. New XBRL tags for EXT-5: `NetIncomeLoss`, `NetCashProvidedByUsedInOperatingActivities`, and prior-year `Assets`, `LongTermDebtNoncurrent`, `AssetsCurrent`, `LiabilitiesCurrent` and shares. EXT-6 formula: EBIT ÷ EV, with EV = market cap + D-6 debt + preferred + minority interest − cash. New XBRL tags for EXT-6: `CashAndCashEquivalentsAtCarryingValue` and `MinorityInterest`. Greenblatt's full Magic Formula needs a rank over the cross-section, so add only the EBIT/EV ratio. Files: the same as change 12, plus `src/data/loader.py`. Effect: information only. This is the largest change, so do it last.

**Do not add these formulas:** Beneish M (UNVERIFIED weights and conflicting cutoffs), Ohlson O (it needs a GNP deflator, which is a new data source), residual income and DCF (forecasts, against MS-4 and M-9), firm-level CAPE (it needs a CPI series), and Tobin's q (we found no source that uses it for stock selection).

## Open questions for the user

Add each question that you accept to the Open Questions section of RULES.md. That section now says "None."

1. **NCAV discount.** Do you want P < NCAV (pp. 390–391, book rule) or P ≤ 2/3 NCAV (p. 381 history, Oppenheimer [EXT])? You can also show both.
2. **Growth formula.** Do you accept a historical g as a deviation from the "expected" g on p. 295? If not, we omit C11-1. Also, do you want a cap on g? The book gives no cap.
3. **EPS basis for the growth formula.** Graham writes "Current (Normal) Earnings." Do you want EPS̄₃ (D-3, Decision Q7) or the latest annual EPS?
4. **1974 variant.** Do you want the 4.4/Y variant as [EXT]? Its page and the definition of Y are UNVERIFIED.
5. **Enterprising tests.** Do you want Ch. 15 tests (C15-1, C15-2) in a defensive screener, as information?
6. **Preferred stock.** Do you want TBV and NTA to subtract preferred stock, as NCAV does?
7. **Outside scores.** Which [EXT] scores do you want: Altman Z'', GP/A, Piotroski F, EBIT/EV? Coefficient checks against the original papers are still necessary.
8. **Coefficients in config.** Do regression coefficients (Altman) count as thresholds that go in `config.yaml`? Or are they definitional constants, like the `10` in M-5? We propose `config.yaml`, to obey the no-magic-numbers rule.
9. **Data source for new tags.** EDGAR coverage of `Liabilities` and `PreferredStockValue` for the 30 tickers is not known. Do you want a fallback to Alpha Vantage `BALANCE_SHEET`? The free key allows about 25 calls per day, and the dividends already use them.
10. **PASS effect.** Do you confirm that all new metrics stay information-only (Decision Q5, Q19)?

## Referenced sources

**Local book (VERIFIED in the PDF for this report or in the research notes).** Graham, B., with Zweig, J., *The Intelligent Investor*, 4th rev. ed., HarperBusiness 2003 printing. File: [refs/The Intelligent Investor - BENJAMIN GRAHAM.pdf](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf). Printed page = PDF page − 14. Pages used: Intro p. 33; Ch. 7 pp. 168–169; [Z] p. 186; [Z] p. 198 fn; Ch. 8 pp. 189–190, 199–200; Ch. 11 pp. 294–296; Ch. 12 p. 319; Ch. 14 pp. 348–350, 353; [Z] pp. 369, 371, 375; Ch. 15 pp. 381, 385–386, 390–391; Ch. 20 pp. 514–517, 520; endnotes p. 585. We read pp. 381, 390 and 391 in the PDF for this report. Pp. 350 and 514–516 come from RULES.md and were not examined again.

**Project files (VERIFIED by a read).** [RULES.md](/Users/madhavgupta/Projects/graham-screener/RULES.md), [CLAUDE.md](/Users/madhavgupta/Projects/graham-screener/CLAUDE.md), [config.yaml](/Users/madhavgupta/Projects/graham-screener/config.yaml), [src/metrics.py](/Users/madhavgupta/Projects/graham-screener/src/metrics.py), [src/screener.py](/Users/madhavgupta/Projects/graham-screener/src/screener.py), [src/web.py](/Users/madhavgupta/Projects/graham-screener/src/web.py), [src/cli.py](/Users/madhavgupta/Projects/graham-screener/src/cli.py), [src/data/edgar.py](/Users/madhavgupta/Projects/graham-screener/src/data/edgar.py), [src/data/models.py](/Users/madhavgupta/Projects/graham-screener/src/data/models.py), [AnswerToQuestions.md](/Users/madhavgupta/Projects/graham-screener/AnswerToQuestions.md).

**Web sources, VERIFIED (the research team read the page, or confirmed the DOI with Crossref).**

| Source | URL |
|---|---|
| Graham, "The Simplest Way to Select Bargain Stocks," *Medical Economics*, 20 Sep 1976 (scan) | https://alphaarchitect.com/wp-content/uploads/2011/04/Simple-and-Easy-Approach-Medical-Economics-Graham-1976.pdf |
| "A Conversation with Benjamin Graham," FAJ 1976 (transcript) | https://bylo.org/bgraham76.html |
| Wikipedia, Graham number | https://en.wikipedia.org/wiki/Graham_number |
| Wikipedia, Benjamin Graham formula | https://en.wikipedia.org/wiki/Benjamin_Graham_formula |
| Investing.com, Graham number | https://www.investing.com/academy/analysis/benjamin-graham-number-definition |
| Investopedia, Graham number | https://www.investopedia.com/terms/g/graham-number.asp |
| Morris, "A Proposed Revision of Benjamin Graham's 1974 Valuation Formula," FAJ 32(6), 1976 (abstract) | https://rpc.cfainstitute.org/research/financial-analysts-journal/1976/a-proposed-revision-of-benjamin-grahams-1974-valuation-formula |
| Oppenheimer, "Ben Graham's Net Current Asset Values: A Performance Update," FAJ 42(6), 1986 (listing) | https://rpc.cfainstitute.org/research/financial-analysts-journal/1986/ben-grahams-net-current-asset-values-a-performance-update |
| Alpha Architect, summary of Oppenheimer 1986 | https://alphaarchitect.com/an-analysis-of-benjamin-grahams-net-current-asset-values-a-performance-update/ |
| AAII, "Graham's Last Will & Testament" | https://www.aaii.com/journal/article/grahams-last-will-testament |
| Fama & French 1993, JFE | https://doi.org/10.1016/0304-405X(93)90023-5 |
| Fama & French 1992, J. Finance | https://doi.org/10.1111/j.1540-6261.1992.tb04398.x |
| Fama & French 2015, JFE | https://doi.org/10.1016/j.jfineco.2014.10.010 |
| Altman 1968, J. Finance | https://doi.org/10.1111/j.1540-6261.1968.tb00843.x |
| Ohlson 1980, J. Accounting Research | https://doi.org/10.2307/2490395 |
| Ohlson 1995, Contemporary Accounting Research | https://doi.org/10.1111/j.1911-3846.1995.tb00461.x |
| Lakonishok, Shleifer & Vishny 1994, J. Finance | https://doi.org/10.1111/j.1540-6261.1994.tb04772.x |
| Tobin 1969, JMCB | https://doi.org/10.2307/1991374 |
| Campbell & Shiller 1988, J. Finance | https://doi.org/10.1111/j.1540-6261.1988.tb04598.x |
| Campbell & Shiller 1998, JPM | https://doi.org/10.3905/jpm.24.2.11 |
| Novy-Marx 2013, JFE | https://doi.org/10.1016/j.jfineco.2013.01.003 |
| Novy-Marx, NBER w15940 | https://www.nber.org/papers/W15940 |
| Basu 1977, J. Finance | https://doi.org/10.1111/j.1540-6261.1977.tb01979.x |
| Beneish 1999, FAJ | https://doi.org/10.2469/faj.v55.n5.2296 |
| Piotroski 2000, J. Accounting Research | https://doi.org/10.2307/2672906 |
| Asness, Frazzini & Pedersen, "Quality minus junk," RAS 2019 | https://doi.org/10.1007/s11142-018-9470-2 |
| McLean & Pontiff 2016, J. Finance | https://doi.org/10.1111/jofi.12365 |
| Hou, Xue & Zhang 2020, RFS | https://ideas.repec.org/a/oup/rfinst/v33y2020i5p2019-2133..html |
| Alpha Architect, value premium summary | https://alphaarchitect.com/is-the-value-premium-smaller-than-we-thought/ |
| Hasler, value premium robustness, Critical Finance Review | https://cfr.ivo-welch.info/forthcoming/papers/hasler2023value.pdf |
| Alpha Architect, international profitability factor | https://alphaarchitect.com/2018/10/the-profitability-factor-international-evidence/ |
| Chicago Booth Review, Piotroski summary | https://www.chicagobooth.edu/review/separating-winners-losers |
| AAII, Greenblatt Magic Formula | https://www.aaii.com/journal/article/greenblatts-magic-formula |
| arXiv 2606.05623 (Ohlson O coefficients, reproduction) | https://arxiv.org/pdf/2606.05623 |
| CFA Institute blog, Beneish cutoff −1.78 | https://blogs.cfainstitute.org/investor/2013/07/29/detetecting-earnings-manipulation-and-fraud-a-light-tutorial-on-probit-analysis |
| Investing.com, Beneish cutoff −2.22 | https://investing.com/academy/analysis/beneish-m-score-definition |

**UNVERIFIED items (the team did not read the primary text, or the claim is from background knowledge).**

| Item | URL |
|---|---|
| Graham Number "first mentioned" in the 1949 edition | https://en.wikipedia.org/wiki/Graham_number |
| 8.5 + 2g first published in *Security Analysis* 1962; page | https://en.wikipedia.org/wiki/Benjamin_Graham_formula |
| 1974 formula constants (4.4, definition of Y) and page in *The Renaissance of Value* | https://en.wikipedia.org/wiki/Benjamin_Graham_formula |
| Primary source of "price ≤ 2/3 NCAV" as a rule | https://alphaarchitect.com/an-analysis-of-benjamin-grahams-net-current-asset-values-a-performance-update/ |
| *Security Analysis* 1934, Ch. XLIII, pages | https://oldschoolvalue.com/gurus/fundamental-ncav-chapter-xliii-of-the-1934-edition-of-security-analysis ; https://www.gurufocus.com/news/233161/benjamin-graham-on-liquidating-value |
| Graham & Rea 10 criteria, exact wording | https://www.aaii.com/journal/article/grahams-last-will-testament |
| Vu 1988 results | https://ideas.repec.org/a/bla/finrev/v23y1988i2p215-25.html |
| Carlisle et al. 2010, net-net returns | https://www.slideshare.net/vidyanshu/net-netgraham-paperjune2010 |
| Xiao & Arnold, London NCAV study | https://test2.ivey.uwo.ca/media/3775553/testing_benjamin_grahams_net_current_asset_value_strategy_in_london.pdf |
| FAJ 1984, "A Test of Ben Graham's Stock Selection Criteria," author and results | https://rpc.cfainstitute.org/research/financial-analysts-journal/1984/a-test-of-ben-grahams-stock-selection-criteria |
| Altman Z and Z'' coefficients and the book-equity X₄ | https://Www.wikipedia.org/wiki/Altman_Z-score ; https://www.wallstreetprep.com/knowledge/altman-z-score |
| Beneish M, six of eight weights | https://en.wikipedia.org/wiki/Beneish_M-score |
| Piotroski nine-signal definitions | https://Www.Wikipedia.org/wiki/Piotroski_F-score |
| Magic Formula EV and NWC definitions | https://Www.Wikipedia.org/wiki/Magic_formula_investing |
| Fama-French HML construction | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html |
| Novy-Marx, "The Quality Dimension of Value Investing" (snippet only) | https://mysimon.rochester.edu/novy-marx/research/QDoVI.pdf |
| QMJ composite structure and country count | https://www.aqr.com/Insights/Research/Working-paper/Quality-minus-Junk |
| Loughran & Wellman 2011, EV/EBITDA | (DOI not found) |
| McLean & Pontiff decay figures | https://doi.org/10.1111/jofi.12365 |
| Coverage of new XBRL tags for the 30 tickers | (not examined against live EDGAR data) |

## Conclusion

The project needs no new data source to show the three formulas with the best Graham support. The Graham Number, TBV per share and per-stock earnings yield use data that the loader already gets. NCAV needs only two more XBRL tags. Thus changes 1 to 8 give the most Mr. Market value for the least risk. The academic scores bring citation weight, but they also bring UNVERIFIED coefficients. They also put the project outside `refs/`, which makes each score a policy decision, not a code task.

The research also shows that popular formulas are not always the most faithful to Graham. The 2/3 NCAV discount and the 4.4/Y growth variant are the most-quoted "Graham" rules. Neither is a rule for the reader in the 1973 text. If the project labels each number as [G], [Z], derived, or [EXT], the user can see how much of each number is Graham and how much is later work.
