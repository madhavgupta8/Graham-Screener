# Graham Screener

A screener for Benjamin Graham's *defensive investor* rules (The Intelligent Investor, Fourth Revised Edition, with Zweig's commentary). `RULES.md` is the source of truth; every threshold lives in `config.yaml`.

**Not investment advice. This tool does no trading and has no broker integration.** Alpaca is used only to read market-data snapshots.

## Setup

```bash
uv sync
```

Create a git-ignored `.env` in the repo root:

```
SEC_USER_AGENT=Your Name your.email@example.com
ALPACA_KEY=...
ALPACA_SECRET=...
ALPHA_VANTAGE_KEY=...
FRED_API_KEY=...
```

A missing variable stops the run with `missing environment variable: NAME` (the name only, never a value). Keys are never written to the cache, logs or CSVs. Always run through `uv run` (system Python is too old). Edit the tickers in `universe.txt` (one per line, `#` comments allowed).

## Commands

```bash
uv run python -m src.cli market  [--config config.yaml] [--as-of YYYY-MM-DD]
uv run python -m src.cli screen  [--config config.yaml] [--as-of YYYY-MM-DD]
uv run python -m src.cli plan    [--config config.yaml] [--as-of YYYY-MM-DD]
```

`--as-of` defaults to today; `{date}` below is that date. CSVs go to `outputs/` (git-ignored).

### `market` -> `market_{date}.csv`
Columns `name, value, source`. Rows: `cape`, `sp500_earnings_yield`, `sp500_dividend_yield`, `aaa_yield` (each with its source and as-of month), `as_of`, `state` (HIGH / NORMAL / LOW / UNKNOWN), then each `reason`, `flag` and `info:*` item. HIGH means CAPE above `market.cape_high` and the S&P earnings yield below the Aaa yield. Manual inputs in `market.overrides` replace fetched values.

### `screen` -> `screen_{date}.csv`, `portfolio_{date}.csv`
One row per ticker: `ticker, name, sector, overall, ch5_overall`, then for each rule `{rule}_status, {rule}_value, {rule}_threshold, {rule}_note` (C14-1 to C14-7 including sub-tests, then C5-2a to C5-4b, then the informational `C8-1`), `stability_index`, and `notes` (data-quality notes joined with `; `). Status is `PASS`, `FAIL`, `NEAR_MISS` (within `screen.near_miss_tolerance`), `INSUFFICIENT_DATA` or `N/A`. `overall` is the Chapter 14 result; `ch5_overall` is the Chapter 5 result. `portfolio_{date}.csv` holds the portfolio checks over the `overall == PASS` names: `P-1` (number of issues within `portfolio.warn_below` to `warn_above`) and `C14-P1` (average 3-year earnings yield at least the Aaa yield). Counts per `overall` status are printed.

The 3-year P/E averaging span is `ch14.growth_avg_years`. Prominence (C5-2b) is relative to the tickers in your universe only, not the whole market; with fewer than `ch5.min_peers` peers it is `INSUFFICIENT_DATA`.

### `plan` -> `plan_{date}.csv`, `dca_{date}.csv` (plus the market CSV)
`plan`: portfolio size, market state, target stock % (`target_stock_pct`, a fraction such as 0.5), initial stock and bond dollars, per-holding dollars (stock dollars / `portfolio.target_issues`), next rebalance date. `dca`: the dollar-cost-averaging schedule (`date, amount, stock_amount, bond_amount, status, note`). While the market is HIGH a new plan is `deferred` (DCA-5); start is `dca.start_date` or the first day of next month.

## Dashboard

```bash
uv run python -m src.web [--config config.yaml]
```

Or double-click a launcher in the project folder; each starts the server with `--open` and opens your browser:

- `Graham Screener.app` (macOS, no Terminal window): a small window shows the address with **Open dashboard** and **Stop**. Opening it while the dashboard is already running just reopens the page. Server output goes to `outputs/web.log`. Rebuild after editing `launchers/GrahamScreener.applescript` with `osacompile -o "Graham Screener.app" launchers/GrahamScreener.applescript`.
- `Graham Screener.command` (macOS, runs in Terminal) or `Graham Screener.bat` (Windows): close the window to stop.

The launchers must stay in the project folder.

Open http://127.0.0.1:8350/ (host and port in `config.yaml` under `web`). The page runs `market`, `plan` and `screen` on first load (the same code as the CLI, writing the same CSVs) and shows:

- **Market:** the verdict, the Shiller P/E against the `market.cape_low` / `cape_high` bands, stock yields against the Aaa bond yield, and Graham's advice for the current state.
- **Screen:** a rule-by-stock matrix (Chapter 14 or Chapter 5, filter by sector and result), the portfolio checks P-1 and C14-P1, and a chart of any one rule against its limit. Select a stock for every value, threshold and data note.
- **Plan:** the stock/bond split within the A-1 range, per-holding dollars, next rebalance date and the monthly DCA calendar.

The server listens on loopback only, serves only files in `web/`, and only starts a run when the request carries the page's own header, so other websites can't trigger runs or spend your API quota. Errors shown in the page never include key values.

## Data sources and limits

- **SEC EDGAR** (XBRL company facts): fundamentals and EPS. History depends on what a company filed in XBRL (roughly 2009 onward); short histories give `INSUFFICIENT_DATA`, not `FAIL`. Requests are spaced by `data.edgar.max_requests_per_sec` (SEC's limit).
- **Alpha Vantage** dividends: the free key allows 25 calls per day, so the first fill of a large universe takes days. Throttled tickers get `INSUFFICIENT_DATA` on the dividend rules (C14-4, C5-3) with a note; results are cached for 90 days. Coverage starts in 1999.
- **Alpaca** market-data snapshots (`data.alpaca.markets`) for latest prices.
- **FRED** series AAA for the Aaa corporate bond yield.
- **Shiller** `ie_data.xls` for CAPE and S&P yields. Earnings and dividends lag the price by several months; the as-of month of each input is printed and written to the CSV.

## Behavioral note and margin of safety

Do not let the market's mood decide for you: Graham's advice on investor temperament (M-10, p. 206) is to keep a fixed plan, rebalance on schedule and ignore price swings. The screens are a margin-of-safety framing (MS-1): they say whether a price leaves room for error, not that a stock will rise. `C8-1` (price near tangible book) is shown for information only.
