# Graham's Own Valuation Formulas and Thresholds for Judging "Mr. Market" Prices

Scope note: page numbers marked **[II-PDF verified]** were checked directly against the project's local copy, `refs/The Intelligent Investor - BENJAMIN GRAHAM.pdf` (4th rev. ed., 1973 text, Zweig commentary, HarperBusiness 2003 printing; printed page = PDF page - 14, as RULES.md states). [G] = Graham's text, [Z] = Zweig's footnotes/commentary. A local file path is given as the source for those items, because the book is not on the open web. Every other item has a web URL. Anything not verified is marked **UNVERIFIED**.

## 1. Exact definitions, formulas and thresholds

### Takeaway
Most of the "Graham formulas" that screeners use do come from Graham's 1973 *Intelligent Investor* text: P/E ≤ 15 on 3-year average EPS, P/E × P/B ≤ 22.5, current ratio ≥ 2, long-term debt ≤ net current assets, 20-year dividend record, 1/3 EPS growth, V = EPS × (8.5 + 2g), and buying below net-current-asset value. The two most famous ones are not in that text as practitioners write them. The **Graham Number** (√(22.5 × EPS × BVPS)) is a later algebraic rearrangement of the 22.5 rule. The **"price ≤ 2/3 of NCAV"** rule does not appear in the 1973 text in that form. Graham's 1973 net-current-asset test is simply price below net current assets.

### Cited findings

**A. Defensive-investor criteria (Intelligent Investor 1973, Ch. 14 "Stock Selection for the Defensive Investor")**
- **Current ratio ≥ 2.** Current assets at least twice current liabilities, for industrials. [G] Ch. 14, p. 348 [II-PDF verified]. Matches RULES.md C14-2a. — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- **Debt vs. net current assets.** Long-term debt ≤ net current assets (working capital), for industrials. Utilities instead use debt ≤ 2× equity at book value. [G] Ch. 14, p. 348. Endnote 2 (p. 585) gives Graham's DJIA counts: in 1960 only 2 of 29 industrials failed each test, and by Dec 1970, 12 failed each [II-PDF verified]. Matches RULES.md C14-2b/2c. — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- **Earnings stability.** Some earnings in each of the past 10 years. **Dividend record:** uninterrupted payments for at least 20 years. **Earnings growth:** EPS up at least one-third over 10 years, using 3-year averages at the start and end. [G] Ch. 14, p. 348. The 20-year dividend idea also appears in Ch. 11, p. 294 ("continuous dividend payments for the last 20 years or more is an important plus factor") [II-PDF verified]. Matches RULES.md C14-3/4/5. — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- **Moderate P/E.** "Current price should not be more than 15 times average earnings of the past three years." [G] Ch. 14, p. 349 [II-PDF verified]. Matches RULES.md C14-6. — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- **Moderate price-to-assets and the 22.5 rule.** Price ≤ 1.5× "book value last reported." However, "the product of the multiplier times the ratio of price to book value should not exceed 22.5." Graham says this "corresponds to 15 times earnings and 1½ times book value" and would admit "9 times earnings and 2.5 times asset value." [G] Ch. 14, p. 349 [II-PDF verified]. Zweig revisits the "blended multiplier" on p. 375 and reports that at least 142 S&P 500 stocks passed it in early 2003 [II-PDF verified]. Matches RULES.md C14-7. — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- **Earnings yield vs. bond yield (portfolio level).** The portfolio's earnings/price ratio should be at least the high-grade bond rate. Ch. 14, p. 350, per RULES.md C14-P1. The margin-of-safety version is in Ch. 20, pp. 514–516: earning power "considerably above the going rate for bonds" (RULES.md M-5, MS-2). Not re-checked in this pass; I rely on the RULES.md extraction. — [RULES.md](/Users/madhavgupta/Projects/graham-screener/RULES.md)

**B. Tangible book value per share**
- Graham's 1973 text uses "net tangible assets" (e.g., Ch. 15, p. 386) and "tangible-asset value," but gives no formula. The formula comes from Zweig's footnote: "Net asset value, book value, balance-sheet value, and tangible-asset value are all synonyms for net worth…; from total shareholders' equity, subtract all 'soft' assets such as goodwill, trademarks, and other intangibles. Divide by the fully diluted number of shares." [Z] footnote, p. 198 [II-PDF verified]. Graham's own threshold: issues "not more than one-third above" tangible-asset value. [G] Ch. 8, pp. 199–200, per RULES.md C8-1. Agrees with RULES.md D-5 and C8-1. — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)

**C. Graham Number = √(22.5 × EPS × BVPS)**
- This is **not** a formula Graham wrote. It is the 22.5 rule (p. 349) solved for price: P ≤ √(22.5 × EPS × BVPS). Wikipedia states that "Graham himself never gave a specific formula or equation." Wikipedia also says the number was "first mentioned" in the 1949 edition, and that claim is **UNVERIFIED**: the 1949 edition was not checked, and Wikipedia's own citation mixes "p. 389" with an archive link to p. 349. — [Wikipedia: Graham number](https://en.wikipedia.org/wiki/Graham_number)
- The derivation 22.5 = 15 (max P/E) × 1.5 (max P/B) matches Graham's own parenthesis on p. 349. — [Investing.com](https://www.investing.com/academy/analysis/benjamin-graham-number-definition); [Investopedia (cited by Wikipedia)](https://www.investopedia.com/terms/g/graham-number.asp)
- **Practitioner deviation:** Graham's 22.5 test uses P/E on **3-year average** EPS (p. 349, and RULES.md Decision Q7). Graham Number calculators usually plug in TTM EPS. — [Investing.com](https://www.investing.com/academy/analysis/benjamin-graham-number-definition)

**D. Net current asset value (NCAV), "net-net," and net working capital**
- **1973 definition (bargain issue).** "A common stock that sells for less than the company's net working capital alone, after deducting all prior obligations… the buyer would pay nothing at all for the fixed assets." [G] Ch. 7, p. 169. A 1957 compilation found about 150 such stocks, and Table 7-4 tracks 85 of them held for two years. [II-PDF verified] — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- The same definition appears elsewhere. Ch. 15, p. 391: "a price less than the applicable net current assets alone—after deducting all prior claims, and counting as zero the fixed and other assets," which worked "between 1923 and 1957" (excluding 1930–32). Introduction, p. 33: "less than their share in the net current assets (working capital) alone… after deducting all liabilities ahead of the stock." Table 15-2 (p. 391) lists prominent companies "Selling at or Below Net-Current-Asset Value." [II-PDF verified] — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- **Formula as Graham means it:** NCAV = current assets − all liabilities and prior claims (including preferred stock). The 1976 FAJ conversation confirms this: "giving no weight to the plant and other fixed assets, and deducting all liabilities in full from the current assets." Graham said over 300 such issues (about 10% of the S&P Stock Guide) existed in Jan 1976. — [A Conversation with Benjamin Graham, FAJ 1976 (bylo.org transcript)](https://bylo.org/bgraham76.html)
- **Terminology conflict:** Ch. 14's Table 14-2 footnote uses "NCA = net current assets" for plain working capital, i.e., current assets − current liabilities (p. 353), and the debt test (C14-2b) uses that meaning too. Ch. 7, Ch. 15 and the Introduction use "net-current-asset value" for the stricter version, after deducting **all** prior obligations. Zweig's p. 186 example (Comverse) subtracts **total** liabilities and calls the result "net working capital." [II-PDF verified]. "Net-net" is practitioner shorthand for the stricter version. I did not find the term in Graham's 1973 text.
- **The 2/3 rule:** I found **no** sentence in the 1973 text saying "buy at ≤ 2/3 of NCAV." The nearest passages are:
  - p. 520: undervalued secondary-company stocks are recommended "when they can be bought at two-thirds or less of their indicated value." That is general intrinsic value, not NCAV.
  - p. 390: Graham prefers issues with "asset values of at least two-thirds the market price." This is a much looser test (price ≤ 1.5× assets).
  - [II-PDF verified for both] — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- The 2/3-of-NCAV rule is widely attributed to Graham in secondary sources and was the rule tested by Oppenheimer (1986): stocks "at or below 66% of their net current asset value," 1970–1983. — [Alpha Architect on Oppenheimer 1986](https://alphaarchitect.com/an-analysis-of-benjamin-grahams-net-current-asset-values-a-performance-update/). The exact Graham primary source for 2/3 × NCAV (a *Security Analysis* edition, or a lecture) is **UNVERIFIED**.
- **Security Analysis (1934):** the NCAV chapter is Ch. XLIII ("Significance of the Current-Asset Value"), with liquidating value next. The 1934 text gives three theses: current-asset value approximates liquidating value; many stocks sell below it; selling persistently below liquidating value is illogical. This comes from secondary summaries. Page numbers are **UNVERIFIED**. — [Old School Value, "Fundamental NCAV – Chapter XLIII of the 1934 Edition"](https://oldschoolvalue.com/gurus/fundamental-ncav-chapter-xliii-of-the-1934-edition-of-security-analysis); [GuruFocus, "Benjamin Graham on Liquidating Value"](https://www.gurufocus.com/news/233161/benjamin-graham-on-liquidating-value)

**E. Enterprising-investor criteria (Intelligent Investor 1973, Ch. 15)**
- Starting from low-multiplier issues ("multipliers under 10," p. 385), Graham adds these tests [II-PDF verified]:
  - current assets ≥ 1.5× current liabilities;
  - debt ≤ 110% of net current assets (industrials);
  - no deficit in the last 5 years;
  - "some current dividend";
  - last year's earnings above 1966's;
  - "Price: Less than 120% net tangible assets."
  - Source: Ch. 15, pp. 385–386 — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- Not in RULES.md (out of scope, since the screener implements the defensive set).

**F. Growth-stock formula V = EPS × (8.5 + 2g)**
- Exact 1973 wording: "Value = Current (Normal) Earnings × (8.5 plus twice the expected annual growth rate)." The growth figure is "that expected over the next seven to ten years." Ch. 11, p. 295 [II-PDF verified]. — [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf)
- Table 11-4 (p. 296) gives multipliers for each growth rate: 0% → 8.5; 2.5% → 13.5; 5% → 18.5; 7.2% → 22.9; 10% → 28.5; 14.3% → 37.1; 20% → 48.5. [II-PDF verified]
- **Graham's caveat**, endnote 7 to Ch. 11 (p. 585): "we do not suggest that this formula gives the 'true value' of a growth stock, but only that it approximates the results of the more elaborate calculations in vogue." [II-PDF verified]
- Wikipedia says the formula was first published in *Security Analysis* 1962 (4th ed., Graham, Dodd, Cottle & Tatham). It also says that moving footnotes to endnotes in later reprints led readers to miss the caveat. The 1962 page number is **UNVERIFIED**. — [Wikipedia: Benjamin Graham formula](https://en.wikipedia.org/wiki/Benjamin_Graham_formula)
- Not currently in RULES.md.

**G. Revised 1974 formula V = EPS × (8.5 + 2g) × 4.4 / Y**
- Graham published this in September 1974 in "The Decade 1965–1974: Its Significance for Financial Analysts," in *The Renaissance of Value* (Financial Analysts Research Foundation). Y = current AAA corporate bond yield, and 4.4 = the average AAA yield in 1962. Wikipedia notes Graham did not specify the bond maturity; the "20-year AAA" reading comes from Stockopedia, not Graham. — [Wikipedia: Benjamin Graham formula](https://en.wikipedia.org/wiki/Benjamin_Graham_formula)
- Independent confirmation of the date and the interest-rate factor: "In September 1974, Benjamin Graham published a new formula…" that "contained an interest rate factor" and a factor for the "expected growth rate over the next seven to ten years," based on a historical rate. — [Morris, "A Proposed Revision of Benjamin Graham's 1974 Valuation Formula," FAJ 32(6), Nov 1976](https://rpc.cfainstitute.org/research/financial-analysts-journal/1976/a-proposed-revision-of-benjamin-grahams-1974-valuation-formula)
- **UNVERIFIED:** the exact printed constants (4.4 and the definition of Y) in Graham's 1974 text and its page number. I could not read the primary text, and the Morris abstract does not print the formula.

**H. Graham's 1976 simplified method (earnings yield vs. AAA, debt rule, sell rule)**
- Primary source, read by OCR of the scanned reprint: "The Simplest Way to Select Bargain Stocks," *Medical Economics*, Special Report, September 20, 1976. — [Alpha Architect PDF](https://alphaarchitect.com/wp-content/uploads/2011/04/Simple-and-Easy-Approach-Medical-Economics-Graham-1976.pdf)
  - **Earnings yield ≥ 2× AAA yield.** Graham selects issues "whose earnings-to-price ratio… is at least twice the average current yield on top-quality (triple-A) corporate bonds." Max P/E = 100 ÷ (2 × AAA yield). With AAA "something over 7 percent," that gives ~7×.
  - **P/E bounds.** Never buy over P/E 10, however low bond yields go. A P/E of 7 is "always allowable" however high they go. EPS is latest, "not projected."
  - **Financial position.** A company "should own at least twice what it owes": stockholders' equity / total assets ≥ 50%.
  - **Portfolio and sell rules.** Hold about 30 stocks. Profit objective of 50% of cost. Sell anything that has not met the objective by the end of the second calendar year after purchase. Keep 25–75% in stocks depending on market level.
  - Graham claims about 15%/yr over a 50-year test.
- **1976 FAJ conversation (Charles Ellis / DLJ seminar Q&A).** Two techniques:
  - buying below net-current-asset value;
  - a P/E of 7 on trailing 12-month earnings, or alternatively "a current dividend return above seven per cent or book value more than 120 percent of price."
  - No 2/3 figure appears in this transcript.
  - — [bylo.org transcript](https://bylo.org/bgraham76.html)
- **Graham & Rea "10 criteria" (secondary).** AAII lists: E/P ≥ 2× AAA; P/E ≤ 40% of the prior high; dividend yield ≥ 2/3 AAA; price ≤ 2/3 tangible book; price < NCAV; current ratio ≥ 2; total debt ≤ equity; total debt < NCAV; EPS doubled over 10 years (~7%/yr); no more than two 5%+ EPS declines in 10 years. — [AAII, "Graham's Last Will & Testament"](https://www.aaii.com/journal/article/grahams-last-will-testament)
  - Many web versions say "price ≤ 2/3 NCAV" and "total debt ≤ 2× NCAV" instead. Which wording Graham/Rea actually used is **UNVERIFIED** and conflicts across sources.

### Inferences
- **Graham Number vs. the 22.5 rule.** The Graham Number is mathematically equivalent to RULES.md C14-7's 22.5 test only when EPS is the 3-year average and BVPS is total book value (RULES.md D-5). If the project ever reports a "Graham Number," it should be labelled a derived quantity, and its EPS basis should follow Decision Q7.
- **Net-net claims should cite p. 169 / p. 391, not "2/3."** The project's local refs support "price < NCAV" (with all prior claims deducted) as Graham's 1973 test. Any "≤ 2/3 NCAV" rule needs an outside source per CLAUDE.md, and should be listed as an Open Question in RULES.md rather than cited to the *Intelligent Investor*.
- **NCAV definition must be explicit.** Ch. 14's "net current assets" (CA − CL, used in C14-2b) and Ch. 7/15's "net-current-asset value" (CA − all liabilities and prior claims) are different quantities. A screener that adds an NCAV test needs a separate definition and should not reuse the C14-2b working-capital figure.
- **The 1976 rules are more aggressive than RULES.md.** Graham's 1976 rule (E/P ≥ 2× AAA, P/E ≤ 7–10) is far stricter than the 1973 portfolio rule in C14-P1 (E/P ≥ the bond rate). The two should not be mixed without a decision.

### Gaps
- No primary text was found for *Security Analysis* 1934/1940/1962 pages: the NCAV chapter, liquidating value, or the 1962 first appearance of 8.5 + 2g.
- No primary text was found for the 1974 "Decade 1965–1974" lecture. The 4.4 constant, the definition of Y and the page are second-hand (Wikipedia).
- The exact primary source for the "price ≤ 2/3 NCAV" rule was not found.

## 2. Which edition / chapter / page defines each, and agreement with RULES.md

### Takeaway
Every *Intelligent Investor* page that RULES.md uses for the Ch. 14 criteria (pp. 348–350, 353, 375) checked out exactly against the local PDF. The formulas missing from RULES.md (8.5 + 2g, NCAV, the Ch. 15 criteria) are on pp. 295–296, 169, 33, 385–386, 390–391 and 585.

### Cited findings (summary table; all II pages [II-PDF verified] against the local PDF unless marked)

| Formula / threshold | Source, edition | Chapter, page | RULES.md status |
|---|---|---|---|
| Current ratio ≥ 2 | II 1973 | Ch. 14, p. 348 | Agrees (C14-2a) |
| LT debt ≤ net current assets | II 1973 | Ch. 14, p. 348; endnote 2 p. 585 | Agrees (C14-2b) |
| 10 yrs positive EPS; 20-yr dividends; +1/3 EPS growth on 3-yr averages | II 1973 | Ch. 14, p. 348 (20-yr dividends also Ch. 11 p. 294) | Agrees (C14-3/4/5) |
| P ≤ 15 × 3-yr avg EPS | II 1973 | Ch. 14, p. 349 | Agrees (C14-6) |
| P/B ≤ 1.5, or P/E × P/B ≤ 22.5 | II 1973 | Ch. 14, p. 349; [Z] p. 375 | Agrees (C14-7) |
| Graham Number √(22.5·EPS·BVPS) | Not Graham's own; derived from p. 349 | — | Not in RULES.md (correct) |
| Tangible book value per share | [Z] fn p. 198; [G] Ch. 8, pp. 199–200 | — | Agrees (D-5, C8-1) |
| Price < NCAV (net working capital after all prior claims) | II 1973 | Intro p. 33; Ch. 7 p. 169; Ch. 15 p. 391 | Not in RULES.md |
| "Two-thirds" passages | II 1973 | p. 520 (2/3 of indicated value); p. 390 (assets ≥ 2/3 of price) | MS-8 cites p. 520 — agrees |
| Enterprising criteria (CR ≥ 1.5, debt ≤ 110% NCA, P < 120% NTA) | II 1973 | Ch. 15, pp. 385–386 | Not in RULES.md |
| V = EPS × (8.5 + 2g) | II 1973 (first in SA 1962, UNVERIFIED) | Ch. 11, p. 295; Table 11-4 p. 296; endnote 7 p. 585 | Not in RULES.md |
| V = EPS × (8.5 + 2g) × 4.4/Y | 1974 lecture, *Renaissance of Value* | page UNVERIFIED | Not in RULES.md |
| Portfolio E/P ≥ high-grade bond yield | II 1973 | Ch. 14, p. 350; Ch. 20, pp. 514–516 | Agrees (C14-P1, M-5); not re-verified in this pass |
| E/P ≥ 2× AAA; equity/assets ≥ 50%; +50% or 2-yr sell | *Medical Economics*, Sept 20, 1976 | interview | Not in RULES.md |
| NCAV chapter | *Security Analysis* 1934 | Ch. XLIII (page UNVERIFIED) | Not in RULES.md |

- Sources: [Local PDF](/Users/madhavgupta/Projects/graham-screener/refs/The%20Intelligent%20Investor%20-%20BENJAMIN%20GRAHAM.pdf); [RULES.md](/Users/madhavgupta/Projects/graham-screener/RULES.md); [Medical Economics 1976 PDF](https://alphaarchitect.com/wp-content/uploads/2011/04/Simple-and-Easy-Approach-Medical-Economics-Graham-1976.pdf); [Wikipedia: Benjamin Graham formula](https://en.wikipedia.org/wiki/Benjamin_Graham_formula); [Old School Value](https://oldschoolvalue.com/gurus/fundamental-ncav-chapter-xliii-of-the-1934-edition-of-security-analysis)
- Citation-practice difference: Wikipedia's Graham formula article cites the same II edition at "pp. 295, 297, 585." This agrees with the local PDF for pp. 295 and 585. — [Wikipedia](https://en.wikipedia.org/wiki/Benjamin_Graham_formula)

### Inferences
- No conflict was found between RULES.md and the local book for any rule RULES.md already implements.
- If the project adds 8.5 + 2g or NCAV, the docstring citations would be "Ch. 11, p. 295" and "Ch. 7, p. 169 / Ch. 15, p. 391."

### Gaps
- *Security Analysis* edition and page cross-references could not be verified from open sources.

## 3. Which are most cited in academic and practitioner literature?

### Takeaway
In academic work, **NCAV / net-nets** is by far the most-tested Graham rule (Oppenheimer 1986, Vu 1988, Greenblatt et al. 1981, Carlisle 2010, Xiao & Arnold 2008). The **8.5 + 2g formula** has an FAJ critique (Morris 1976). In practitioner and retail tools, the **Graham Number** and the **8.5 + 2g / 4.4/Y formula** dominate. I found no quantitative citation counts.

### Cited findings
- **Oppenheimer (1986)**, "Ben Graham's Net Current Asset Values: A Performance Update," *FAJ* 42(6), Nov–Dec 1986. Buying at or below 2/3 NCAV beat the market over 1970–1983, and the most-discounted portfolios did best. — [CFA Institute listing](https://rpc.cfainstitute.org/research/financial-analysts-journal/1986/ben-grahams-net-current-asset-values-a-performance-update); [Alpha Architect summary](https://alphaarchitect.com/an-analysis-of-benjamin-grahams-net-current-asset-values-a-performance-update/)
  - Alpha Architect cautions that the study was built "in a rather manual and laborious manner" and that one table may report arithmetic rather than geometric means. — [Alpha Architect](https://alphaarchitect.com/an-analysis-of-benjamin-grahams-net-current-asset-values-a-performance-update/)
- **Vu (1988)**, "An Empirical Analysis of Ben Graham's Net Current Asset Value Rule," *The Financial Review* 23(2): 215–225. — [IDEAS/RePEc](https://ideas.repec.org/a/bla/finrev/v23y1988i2p215-25.html). The findings could not be retrieved (**UNVERIFIED**).
- **Carlisle et al. (2010)**, "Ben Graham's Net Nets: Seventy-Five Years Old and Outperforming": reportedly more than 20%/yr, 1984–2008. Seen only via a SlideShare copy, so **UNVERIFIED**. — [SlideShare copy](https://www.slideshare.net/vidyanshu/net-netgraham-paperjune2010)
- **Other academic NCAV work.** One review says academic interest in Graham's method "has been relatively sparse," and groups Greenblatt et al. (1981), Oppenheimer (1986) and Vu (1988) as the NCAV studies. That claim comes from search-result text for Xiao & Arnold's London study; the PDF returned 403. — [Ivey (Xiao & Arnold, London NCAV)](https://test2.ivey.uwo.ca/media/3775553/testing_benjamin_grahams_net_current_asset_value_strategy_in_london.pdf)
- **Morris (1976), FAJ 32(6).** A critique of the 1974 4.4/Y formula: it argues that using a historical growth rate and then discounting at current, inflation-driven rates is a mistake. — [CFA Institute](https://rpc.cfainstitute.org/research/financial-analysts-journal/1976/a-proposed-revision-of-benjamin-grahams-1974-valuation-formula)
- **Criteria-set tests.** An FAJ 1984 article, "A Test of Ben Graham's Stock Selection Criteria," exists. The author and findings were not retrieved (**UNVERIFIED**). — [CFA Institute listing](https://rpc.cfainstitute.org/research/financial-analysts-journal/1984/a-test-of-ben-grahams-stock-selection-criteria)
- **Practitioner prevalence (qualitative).**
  - The Graham Number has a Wikipedia article, an Investopedia entry, and calculators on YCharts, TradingView and Omni Calculator. — [Wikipedia](https://en.wikipedia.org/wiki/Graham_number); [YCharts](https://ycharts.com/glossary/terms/graham_number); [TradingView](https://www.tradingview.com/script/4YK3z13s-graham-number/)
  - The 8.5 + 2g formula has its own Wikipedia article. — [Wikipedia](https://en.wikipedia.org/wiki/Benjamin_Graham_formula)
  - AAII runs Graham-based screens using the 10 criteria. — [AAII](https://www.aaii.com/journal/article/grahams-last-will-testament)

### Inferences
- **The best-cited formulas are the least faithful.** The rules academics test most (2/3 NCAV) and the tools retail investors use most (the Graham Number, 4.4/Y) are the ones whose exact Graham wording is weakest in the 1973 primary text. The Ch. 14 defensive criteria the project already uses are the best documented in Graham's own words.

### Gaps
- No Google Scholar or SSRN citation counts were collected, so the "most cited" ranking is qualitative.
- The findings of Vu (1988), Greenblatt et al. (1981) and the 1984 FAJ criteria test were not retrieved.
- Graham's 1972 "Renaissance of Value" lecture and other lectures were not located in primary form.
