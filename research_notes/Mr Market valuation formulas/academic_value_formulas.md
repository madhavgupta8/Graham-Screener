# Post-Graham Academic and Practitioner Formulas for Judging Whether a Stock's Price Is Too High or Too Low (Value / Quality / Distress Scores)

Research date: 2026-12-06.

Notes on method and reliability:
- **Citation counts.** Google Scholar refused automated access: the request redirected to a Google "sgsync" check, which was not bypassed. OpenAlex and Semantic Scholar returned HTTP 429 (rate-limited). All counts below are therefore **Crossref "is-referenced-by-count" values, pulled 2026-12-06 from `https://api.crossref.org/works/<DOI>`**. Crossref counts only citations from Crossref-registered works, so they run far below Google Scholar (often 3 to 6 times lower; this ratio is my estimate and was not checked). They are good for ranking papers against each other, not for quoting a Scholar-style figure.
- **Unverified items.** Anything marked **[UNVERIFIED]** comes from background knowledge or a secondary source and was not checked against the original paper this session. It should be checked against `refs/` or the original paper before it goes into `RULES.md` (per CLAUDE.md, "Don't guess").
- **Thresholds.** Per project CLAUDE.md, all thresholds below belong in `config.yaml`, not in code.

---

## Q1. Exact formulas, variables, thresholds, original papers, and citation counts

### Takeaway
Each formula below has a primary paper with a DOI-verified venue and year, plus a Crossref citation count. Coefficients for Altman Z/Z'', Beneish M and Ohlson O were checked against secondary sources only. The Altman and Ohlson original PDFs were not reachable this session.

### Cited Findings

#### Citation ranking (Crossref, 2026-12-06; DOI links are the source for venue, year and count)
| Rank | Paper | Venue (year) | Crossref cites | DOI |
|---|---|---|---|---|
| 1 | Fama & French, "Common risk factors in the returns on stocks and bonds" (HML/SMB factors) | Journal of Financial Economics (1993) | 21,207 | [10.1016/0304-405X(93)90023-5](https://doi.org/10.1016/0304-405X(93)90023-5) |
| 2 | Altman, "Financial Ratios, Discriminant Analysis and the Prediction of Corporate Bankruptcy" (Z-Score) | Journal of Finance (1968) | 12,593 | [10.1111/j.1540-6261.1968.tb00843.x](https://doi.org/10.1111/j.1540-6261.1968.tb00843.x) |
| 3 | Fama & French, "A five-factor asset pricing model" (adds RMW profitability, CMA investment) | JFE (2015) | 7,434 | [10.1016/j.jfineco.2014.10.010](https://doi.org/10.1016/j.jfineco.2014.10.010) |
| 4 | Fama & French, "The Cross-Section of Expected Stock Returns" (size, B/M) | Journal of Finance (1992) | 6,146 | [10.1111/j.1540-6261.1992.tb04398.x](https://doi.org/10.1111/j.1540-6261.1992.tb04398.x) |
| 5 | Ohlson, "Financial Ratios and the Probabilistic Prediction of Bankruptcy" (O-Score) | Journal of Accounting Research (1980) | 4,294 | [10.2307/2490395](https://doi.org/10.2307/2490395) |
| 6 | Ohlson, "Earnings, Book Values, and Dividends in Equity Valuation" (residual income model) | Contemporary Accounting Research (1995) | 3,741 | [10.1111/j.1911-3846.1995.tb00461.x](https://doi.org/10.1111/j.1911-3846.1995.tb00461.x) |
| 7 | Lakonishok, Shleifer & Vishny, "Contrarian Investment, Extrapolation, and Risk" | Journal of Finance (1994) | 3,204 | [10.1111/j.1540-6261.1994.tb04772.x](https://doi.org/10.1111/j.1540-6261.1994.tb04772.x) |
| 8 | Tobin, "A General Equilibrium Approach to Monetary Theory" (q) | Journal of Money, Credit and Banking (1969) | 3,198 | [10.2307/1991374](https://doi.org/10.2307/1991374) |
| 9 | Campbell & Shiller, "Stock Prices, Earnings, and Expected Dividends" (smoothed/10-yr earnings) | Journal of Finance (1988) | 1,936 | [10.1111/j.1540-6261.1988.tb04598.x](https://doi.org/10.1111/j.1540-6261.1988.tb04598.x) |
| 10 | Novy-Marx, "The other side of value: The gross profitability premium" | JFE (2013) | 1,779 | [10.1016/j.jfineco.2013.01.003](https://doi.org/10.1016/j.jfineco.2013.01.003) |
| 11 | Basu, "Investment Performance of Common Stocks in Relation to Their Price-Earnings Ratios" | Journal of Finance (1977) | 1,087 | [10.1111/j.1540-6261.1977.tb01979.x](https://doi.org/10.1111/j.1540-6261.1977.tb01979.x) |
| 12 | Beneish, "The Detection of Earnings Manipulation" (M-Score) | Financial Analysts Journal (1999) | 903 | [10.2469/faj.v55.n5.2296](https://doi.org/10.2469/faj.v55.n5.2296) |
| 13 | Piotroski, "Value Investing: The Use of Historical Financial Statement Information to Separate Winners from Losers" (F-Score) | Journal of Accounting Research (2000) | 869 | [10.2307/2672906](https://doi.org/10.2307/2672906) |
| 14 | Asness, Frazzini & Pedersen, "Quality minus junk" | Review of Accounting Studies (online 2018; vol. 24, 2019) | 496 | [10.1007/s11142-018-9470-2](https://doi.org/10.1007/s11142-018-9470-2) |
| 15 | Campbell & Shiller, "Valuation Ratios and the Long-Run Stock Market Outlook" (CAPE) | Journal of Portfolio Management (1998) | 432 | [10.3905/jpm.24.2.11](https://doi.org/10.3905/jpm.24.2.11) |
| n/a | Greenblatt, *The Little Book That Beats the Market* (Magic Formula) | Book (Wiley, 2005 [UNVERIFIED year]) | no Crossref DOI | — |
| n/a | Damodaran DCF (books / NYU site) | Books and website | no single DOI | — |
| n/a | EV/EBITDA (practitioner multiple; academic test: Loughran & Wellman, JFQA 2011 [UNVERIFIED]) | — | DOI lookup failed (the DOI tried resolved to a different paper) | — |

Out-of-sample meta-evidence papers, also from Crossref:
- McLean & Pontiff, "Does Academic Research Destroy Stock Return Predictability?", Journal of Finance, 2016: 1,485 cites ([doi](https://doi.org/10.1111/jofi.12365)).
- Hou, Xue & Zhang, "Replicating Anomalies", Review of Financial Studies, 2020: 1,085 cites ([doi](https://doi.org/10.1093/rfs/hhy131)).

#### 1. Book-to-market / HML (Fama & French 1992, 1993)
- B/M = book common equity / market equity. HML = average of (Small-High + Big-High) minus average of (Small-Low + Big-Low). Portfolios are formed each June using NYSE 30th/70th B/M breakpoints and a median size split; book equity comes from the fiscal year ending in calendar year t−1 and market equity from December t−1 — **[UNVERIFIED; standard construction per the Ken French Data Library, https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html, not fetched this session]**.
- Fama & French measured a larger value premium in July 1963–June 1991 than in the out-of-sample period July 1991–June 2019 — [Alpha Architect summary of Fama & French "The Value Premium" (2020 working paper)](https://alphaarchitect.com/is-the-value-premium-smaller-than-we-thought/). The journal version (reportedly Review of Asset Pricing Studies, 2021) was **not confirmed**.
- Hasler: across alternative HML constructions, the average in-sample value premium is 0.09%/month smaller than the original estimate. From Jan 1992 to Dec 2021, the original vs. average-HML difference is 0.05%/month (t = 0.72) — [Hasler (Critical Finance Review, forthcoming)](https://cfr.ivo-welch.info/forthcoming/papers/hasler2023value.pdf).

#### 2. Earnings yield E/P (Basu 1977)
- E/P = trailing earnings per share / price; low-P/E (high E/P) portfolios outperform. Paper confirmed as J. Finance 1977 ([doi](https://doi.org/10.1111/j.1540-6261.1977.tb01979.x)). Basu's exact portfolio sort (quintiles of NYSE stocks, 1957–1971) is **[UNVERIFIED]**.

#### 3. Shiller CAPE / P/E10 (Campbell & Shiller 1988, 1998)
- CAPE = real price / average of the prior 10 years of real (CPI-deflated) earnings. It applies at the market (index) level, not to individual firms. Papers confirmed: [1988 J. Finance](https://doi.org/10.1111/j.1540-6261.1988.tb04598.x), [1998 JPM](https://doi.org/10.3905/jpm.24.2.11). Formula text is **[UNVERIFIED this session]**.
- Shiller's data page (http://www.econ.yale.edu/~shiller/data.htm) refused the connection (ECONNREFUSED) on 2026-12-06. Its current host was not verified.

#### 4. Piotroski F-Score (2000)
- Universe: the highest B/M quintile, limited to firms with enough data for all nine signals. F_SCORE is the sum of nine binary signals (0–9) — [Chicago Booth Review, "Separating Winners from Losers"](https://www.chicagobooth.edu/review/separating-winners-losers).
- The nine signals, each 1 if true, else 0 — [Wikipedia, Piotroski F-score](https://Www.Wikipedia.org/wiki/Piotroski_F-score). Exact definitions are **[UNVERIFIED against the original paper]**:
  - Profitability:
    1. ROA = net income before extraordinary items / beginning total assets > 0
    2. CFO / beginning total assets > 0
    3. ΔROA > 0
    4. Accrual: CFO/assets > ROA
  - Leverage and liquidity:
    5. Δ(long-term debt / average total assets) < 0
    6. Δ(current ratio) > 0
    7. No common equity issued in the prior year
  - Operating efficiency:
    8. Δ(gross margin) > 0
    9. Δ(asset turnover = sales / beginning assets) > 0
- Thresholds: high = 8–9, low = 0–1. High-score firms returned +13.4% and low-score firms −9.6% (one-year market-adjusted). High-score firms beat the generic high-B/M portfolio by 7.5% and low-score firms by about 23% — [Chicago Booth Review](https://www.chicagobooth.edu/review/separating-winners-losers). The sample was 1976–1996 per a [Yahoo Finance summary](https://uk.finance.yahoo.com/news/one-indicator-rule-them-f-124236614.html) (secondary source).

#### 5. Altman Z-Score (1968) and the Z'' variant
- Original public-manufacturer model: Z = 1.2·X1 + 1.4·X2 + 3.3·X3 + 0.6·X4 + 1.0·X5. The variables are **[coefficients and definitions from background knowledge; cutoffs confirmed by [Wikipedia](https://Www.wikipedia.org/wiki/Altman_Z-score) via search]**:
  - X1 = working capital / total assets
  - X2 = retained earnings / total assets
  - X3 = EBIT / total assets
  - X4 = market value of equity / total liabilities
  - X5 = sales / total assets
  - Cutoffs: Z > 2.99 safe; Z < 1.81 distress.
- Z'' for non-manufacturers and emerging markets: Z'' = 6.56·X1 + 3.26·X2 + 6.72·X3 + 1.05·X4. It drops the sales/assets term, and X4 = **book** equity / total liabilities **[book-equity definition UNVERIFIED]**. Zones: safe > 2.6; grey 1.1–2.6; distress < 1.1. The emerging-market version adds a constant of 3.25 — [Wikipedia](https://Www.wikipedia.org/wiki/Altman_Z-score); [Wall Street Prep](https://www.wallstreetprep.com/knowledge/altman-z-score).
- Altman's own NYU PDF (https://pages.stern.nyu.edu/~ealtman/Zscores.pdf) returned HTTP 500, so the coefficients were not checked against the primary source.

#### 6. Greenblatt Magic Formula
- Earnings yield = EBIT / EV. Return on capital = EBIT / (net working capital + net fixed assets). Rank stocks on each, sum the two ranks, and buy the lowest combined rank. Utilities and financials are excluded (and ADRs, per Wikipedia); the usual market-cap floor is above $50M — [AAII](https://www.aaii.com/journal/article/greenblatts-magic-formula); [Wikipedia](https://Www.Wikipedia.org/wiki/Magic_formula_investing).
- Worked example of the rank sum: ROC rank 232 + EY rank 153 = combined score 385 — [Wikipedia](https://Www.Wikipedia.org/wiki/Magic_formula_investing).
- The EV definition (market cap + debt − excess cash) and NWC excluding excess cash are **[UNVERIFIED; from the book per background knowledge]**.

#### 7. Beneish M-Score (1999, eight-variable)
- M = −4.84 + 0.920·DSRI + 0.528·GMI + 0.404·AQI + 0.892·SGI + 0.115·DEPI − 0.172·SGAI + 4.679·TATA − 0.327·LVGI. The intercept and DSRI weight were confirmed by search ([Wikipedia](https://en.wikipedia.org/wiki/Beneish_M-score); [OSU case handout](https://bpb-us-w2.wpmucdn.com/u.osu.edu/dist/3/40936/files/2016/12/M-Score-pa6gdy.pdf)). Some sources list TATA as 4.697. The other six weights are **[UNVERIFIED]**.
- Indices (year t vs t−1) **[definitions UNVERIFIED]**:
  - DSRI = (receivables/sales)_t / (receivables/sales)_t−1
  - GMI = gross margin_t−1 / gross margin_t
  - AQI = [1 − (current assets + net PP&E)/total assets]_t / same_t−1
  - SGI = sales_t / sales_t−1
  - DEPI = depreciation rate_t−1 / depreciation rate_t, where rate = depreciation / (depreciation + net PP&E)
  - SGAI = (SG&A/sales)_t / (SG&A/sales)_t−1
  - LVGI = [(current liabilities + LTD)/total assets]_t / same_t−1
  - TATA = (income from continuing operations − CFO) / total assets
- Threshold: −1.78 is the cutoff tied to Beneish's published work ([CFA Institute Enterprising Investor](https://blogs.cfainstitute.org/investor/2013/07/29/detetecting-earnings-manipulation-and-fraud-a-light-tutorial-on-probit-analysis)). Practitioner sites use −2.22 ([Investing.com](https://investing.com/academy/analysis/beneish-m-score-definition); [GuruFocus](https://m.gurufocus.com/glossary/mscore?search=SC)). **Conflict: −1.78 (academic) vs −2.22 (practitioner).**

#### 8. Ohlson O-Score (1980)
- Coefficients from an arXiv paper that reproduces the original logit; **not checked against the 1980 original** — [arXiv 2606.05623](https://arxiv.org/pdf/2606.05623):
  - O = −1.32 − 0.407·SIZE + 6.03·TLTA − 1.43·WCTA + 0.0757·CLCA − 1.72·OENEG − 2.37·NITA − 1.83·FUTL + 0.285·INTWO − 0.521·CHIN
  - SIZE = log(total assets / GNP price-level index)
  - P(bankruptcy) = 1/(1+e^(−O))
- Variable definitions **[UNVERIFIED]**:
  - TLTA = total liabilities / total assets
  - WCTA = working capital / total assets
  - CLCA = current liabilities / current assets
  - OENEG = 1 if total liabilities > total assets
  - NITA = net income / total assets
  - FUTL = funds from operations / total liabilities
  - INTWO = 1 if net income < 0 in each of the last two years
  - CHIN = (NI_t − NI_t−1)/(|NI_t| + |NI_t−1|)
- Threshold: probability 0.5 (default within two years) — [Wikipedia, Ohlson O-score](https://en.wikipedia.org/wiki/Ohlson_O-score).

#### 9. Gross profitability (Novy-Marx 2013)
- GP/A = (revenue − cost of goods sold) / total assets. It predicts the cross-section of returns about as well as B/M (sample 1962–2010). Profitable firms are less distress-prone and have lower operating leverage — [NBER w15940](https://www.nber.org/papers/W15940); [NBER PDF](https://www.nber.org/system/files/working_papers/w15940/w15940.pdf).
- The factor holds across 19 developed international markets — [Alpha Architect](https://alphaarchitect.com/2018/10/the-profitability-factor-international-evidence/).

#### 10. Tobin's q (1969)
- q = market value of the firm / replacement cost of assets. A common practical approximation is the Chung & Pruitt (1994) form: (MV equity + book value of liabilities) / book total assets **[UNVERIFIED]**. Paper: [JMCB 1969](https://doi.org/10.2307/1991374). Tobin's q is mainly a corporate-finance or investment measure. It is not a well-documented stock-selection signal (no source found this session).

#### 11. EV/EBITDA
- EV = market cap + debt (+ preferred + minority interest) − cash; EBITDA = operating income + D&A **[UNVERIFIED definitions]**. The main academic test is Loughran & Wellman (JFQA 2011), "New Evidence on the Relation Between the Enterprise Multiple and Average Stock Returns" **[UNVERIFIED: the paper was not retrieved; the DOI tried pointed to a different paper]**.

#### 12. Lakonishok, Shleifer & Vishny (1994) contrarian ratios
- B/M, cash flow/price (C/P, where cash flow = earnings + depreciation), E/P, and 5-year sales growth (GS). The "value" portfolio combines high C/P with low past GS, against "glamour" stocks. The paper argues the value premium reflects investor extrapolation, not risk. Paper: [J. Finance 1994](https://doi.org/10.1111/j.1540-6261.1994.tb04772.x). The specific ratio definitions and return spreads are **[UNVERIFIED this session]**.

#### 13. Quality minus Junk (Asness, Frazzini & Pedersen)
- Review of Accounting Studies 24(1), pp. 34–112 (2019). They define quality as characteristics that investors should be willing to pay a higher price for. High-quality stocks trade at only modestly higher prices yet earn high risk-adjusted returns, while junk stocks earn negative risk-adjusted returns. A low price of quality predicts higher future QMJ returns — [Springer](https://link.springer.com/10.1007/s11142-018-9470-2); [AQR working-paper page](https://www.aqr.com/Insights/Research/Working-paper/Quality-minus-Junk); [NBER w26060 PDF](https://www.nber.org/system/files/working_papers/w26060/w26060.pdf).
- Composite structure: Quality = z(Profitability + Growth + Safety + Payout), with each part an average of z-scored ranks.
  - Profitability: GPOA, ROE, ROA, CFOA, GMAR, low accruals.
  - Growth: 5-year changes in those measures.
  - Safety: low beta, low idiosyncratic volatility, low leverage, low O-score, high Z-score, low earnings volatility.
  - Payout: low net equity issuance, low net debt issuance, high net payout.
  - **[UNVERIFIED: the publisher PDF could not be parsed; this structure is from background knowledge]**.

#### 14. Residual income (Ohlson 1995) / Damodaran DCF
- Residual income: V₀ = B₀ + Σ_{t≥1} E[(NI_t − r·B_{t−1})] / (1+r)^t, under the clean-surplus relation B_t = B_{t−1} + NI_t − D_t. Paper: [CAR 1995](https://doi.org/10.1111/j.1911-3846.1995.tb00461.x). The formula is **[UNVERIFIED against the paper text]**.
- The V/P ratio of Frankel & Lee (1998, J. Accounting & Economics) is the main return-prediction application **[UNVERIFIED, not retrieved]**.
- Damodaran DCF: value = Σ FCFF_t/(1+WACC)^t + terminal value, where terminal value = FCFF_{n+1}/(WACC − g). Damodaran's NYU site (https://pages.stern.nyu.edu/~adamodar/) publishes implied equity risk premiums and industry datasets **[UNVERIFIED: site not fetched this session]**.

### Inferences
- By Crossref counts, the most-cited items are the Fama-French factor papers (1993 > 2015 > 1992), then Altman 1968, Ohlson 1980 and Ohlson 1995, then LSV 1994 and Tobin 1969. Piotroski, Beneish and QMJ are far less cited academically but are widely used by practitioners.
- Altman Z (1968) is the most-cited single-firm *score*. Among return-predicting *stock-selection* formulas, B/M (Fama-French) is by far the most cited.

### Gaps
- No Google Scholar or SSRN counts: Scholar blocked automated access, and OpenAlex and Semantic Scholar rate-limited (HTTP 429).
- Not retrieved this session:
  - Primary-source coefficient checks for Altman (NYU PDF returned HTTP 500), Ohlson 1980, and Beneish (six of eight weights).
  - The Greenblatt book and Gray & Carlisle's EBIT/TEV backtests.
  - Loughran & Wellman's EV/EBITDA paper.
  - Basu's exact sort.
  - LSV return spreads.
- Shiller's data page refused the connection, so its current URL and update status are unknown.

---

## Q2. Which are cited most, and which are best supported by out-of-sample evidence?

### Takeaway
B/M (HML) is the most cited and was later confirmed on pre-1963 US data, but its premium was clearly weaker out of sample (1991–2019). Gross profitability, quality composites, and value combined with quality have the strongest support across international markets. Most published anomalies, in general, fail strict replication.

### Cited Findings
- **Replication.** In Hou, Xue & Zhang (RFS 2020), 65% of 452 anomalies fail |t| ≥ 1.96 when microcaps are handled with NYSE breakpoints and value-weighted returns, and 82% fail at t ≥ 2.78. Anomalies that do replicate are much smaller than originally reported — [RePEc/IDEAS](https://ideas.repec.org/a/oup/rfinst/v33y2020i5p2019-2133..html); [NBER w23394](https://www.nber.org/papers/w23394).
- **Post-publication decay.** McLean & Pontiff (2016) is the key paper (J. Finance, [doi](https://doi.org/10.1111/jofi.12365); 1,485 Crossref cites). Its estimate, roughly a 26% out-of-sample and 58% post-publication decline in anomaly returns, is **[UNVERIFIED: abstract not fetched]**.
- **Value premium.**
  - Strong in July 1926–June 1963 (Fama-French 1997 working paper), but smaller in the July 1991–June 2019 out-of-sample period than in 1963–1991 — [Alpha Architect summary](https://alphaarchitect.com/is-the-value-premium-smaller-than-we-thought/).
  - Hasler's robustness check finds no significant gap after 1992 between the original HML and the average of alternative constructions (0.05%/month, t = 0.72) — [Hasler, CFR](https://cfr.ivo-welch.info/forthcoming/papers/hasler2023value.pdf).
- **Gross profitability.** GP/A predicts returns about as well as B/M (1962–2010) and holds across 19 developed international markets — [NBER w15940](https://www.nber.org/papers/W15940); [Alpha Architect](https://alphaarchitect.com/2018/10/the-profitability-factor-international-evidence/).
- **Value + quality.** In Novy-Marx's comparison of joint value-and-quality strategies, only Greenblatt's Magic Formula and strategies that measure quality with the F-score or gross profitability beat traditional value. This was reported via search snippets from Novy-Marx, "The Quality Dimension of Value Investing" — [Rochester PDF](https://mysimon.rochester.edu/novy-marx/research/QDoVI.pdf) (snippet only; full paper not read).
- **Piotroski F-Score.**
  - Original result: about 23% spread between high- and low-score firms within high B/M, 1976–1996 — [Chicago Booth Review](https://www.chicagobooth.edu/review/separating-winners-losers).
  - Later replications are mixed. A 2012–2014 bachelor's thesis found no benefit ([EUR thesis](https://thesis.eur.nl/pub/56989/475285.pdf)), while South African evidence found that the score separates strong and weak firms ([UCT](https://open.uct.ac.za/bitstreams/610cf0a0-c620-4f89-bffc-c2b9b6396c1c/download)). Both are student or low-tier sources.
- **QMJ.** Published as a 24-country study **[country count UNVERIFIED]**. Its key out-of-sample-style evidence is that high-quality stocks earn positive and junk stocks negative risk-adjusted returns — [Springer](https://link.springer.com/10.1007/s11142-018-9470-2).
- **Magic Formula.** Practitioner commentary questions whether it still works in recent years — [Seeking Alpha, "Has the Magic Formula Lost Its Sparkle?"](https://seekingalpha.com/article/4176166-has-the-magic-formula-lost-its-sparkle); [Motley Fool](https://www.fool.com/investing/general/2015/02/07/why-this-67-billion-hedge-fund-strategy-doesnt-wor.aspx). Both are secondary and opinion sources.

### Inferences
- Best out-of-sample support, in my judgement:
  1. Profitability/quality (GP/A, Fama-French RMW, QMJ): international and post-publication evidence.
  2. B/M and E/P value: long history and international, but post-1991 US weakness.
  3. Distress scores (Altman Z, Ohlson O): these predict *bankruptcy* well, but they are risk filters, not return predictors.
  4. F-Score and Beneish M: mainly within-value filters, with mixed independent replications.
- For a Graham-style screener, the evidence supports using value (E/P, B/M, EBIT/EV) plus a quality or profitability filter (GP/A or F-Score), with Z''/M-Score as red-flag vetoes, rather than any single ratio.

### Gaps
- Direct Hou-Xue-Zhang survival rates for the value and profitability categories were not retrieved.
- The McLean-Pontiff decay numbers were not verified.
- The Fama-French "The Value Premium" journal citation (RAPS 2021?) was not confirmed.
- CAPE's forecasting R² and out-of-sample evidence (e.g. Goyal & Welch 2008 critique) were not researched this session.

---

## Q3. Which need only SEC EDGAR XBRL company facts plus a daily price feed?

### Takeaway
Most firm-level scores can be computed from EDGAR XBRL facts plus price × shares: E/P, B/M, EV/EBIT, EV/EBITDA, Magic Formula, F-Score, Altman Z/Z'', Beneish M, GP/A, approximate Tobin's q, and the LSV ratios. Ohlson O, full QMJ, residual income/DCF and market-level CAPE each need at least one external input.

### Cited Findings
- Altman Z'' drops the sales term and is aimed at non-manufacturers — [Wikipedia](https://Www.wikipedia.org/wiki/Altman_Z-score). With book equity in X4 [UNVERIFIED], Z'' needs no price data at all.
- Ohlson's SIZE term divides total assets by a **GNP price-level index** — [arXiv 2606.05623](https://arxiv.org/pdf/2606.05623). This is a macro series not found in EDGAR.
- Magic Formula inputs are EBIT, EV, net working capital and net fixed assets, excluding financials and utilities — [AAII](https://www.aaii.com/journal/article/greenblatts-magic-formula).
- GP/A uses only revenue, COGS and total assets — [NBER w15940](https://www.nber.org/papers/W15940).

### Inferences
Feasibility by formula. XBRL tag names are common us-gaap/dei tags from background knowledge and are **[UNVERIFIED for coverage per company]**.

| Formula | EDGAR + price only? | Notes |
|---|---|---|
| E/P (Basu) | Yes | EarningsPerShareDiluted or NetIncomeLoss / (price × dei:EntityCommonStockSharesOutstanding) |
| B/M (FF) | Yes | StockholdersEquity / market cap; HML *portfolio* returns need a cross-section, but firm-level B/M does not |
| CAPE (market-level) | **No** (index-level; Shiller data + CPI) | A firm-level "P/E10" is possible: XBRL facts mostly start around 2009, so about 10 years now exist, but it needs CPI (external) for real terms |
| Piotroski F | Yes | Needs two consecutive annual filings; equity-issuance signal from shares outstanding or stock-issuance tags |
| Altman Z (1968) | Yes | X4 uses market cap (price × shares) |
| Altman Z'' | Yes (no price needed) | Suits non-manufacturers; banks and insurers should still be excluded |
| Magic Formula | Yes | EBIT ≈ OperatingIncomeLoss; EV = market cap + debt − cash; needs a cross-section to rank |
| Beneish M | Yes | Depreciation and SG&A tags vary across filers, so expect missing values |
| Ohlson O | **No** (needs GNP/GDP deflator, e.g. FRED) | Otherwise EDGAR-only |
| GP/A (Novy-Marx) | Yes | GrossProfit, or Revenues − CostOfRevenue; Assets |
| Tobin's q (approximate) | Yes | (market cap + Liabilities) / Assets |
| EV/EBITDA | Yes | Needs a D&A tag |
| LSV ratios | Yes | B/M, E/P, C/P (NI + D&A), 5-year sales growth (needs 6 years of filings) |
| QMJ (full) | Partially | Beta and IVOL need a market-index return series (from the price feed); O-score part needs a deflator; growth parts need 5 years of history |
| Residual income / DCF | **No** | Needs a cost of equity (risk-free rate + equity risk premium, e.g. Damodaran) and earnings or cash-flow forecasts, which are assumptions |

### Gaps
- XBRL tag coverage per company and per formula was not checked against live EDGAR company-facts responses this session.
- Whether the project's existing loader (`src/data/loader.py`) already maps these tags was not checked; that was out of scope.
