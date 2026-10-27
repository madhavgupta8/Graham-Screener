# Task: Bootstrap a "Graham Defensive Investor" stock screener repo

## Source of truth
- The ONLY authority is the book in `refs/` (The Intelligent Investor, Third Edition).
- Do NOT use outside investing knowledge, blogs, or your own opinions.
- Every rule implemented must cite chapter + page/section from `refs/`.
- If the book is ambiguous or silent on something, STOP and list it under
  "Open Questions" in RULES.md instead of guessing.

## Step 1 — Read & extract (no code yet)
Read the book in `refs/` and create `RULES.md` containing:
1. Defensive investor stock selection criteria (Ch. 5 and Ch. 14).
2. Stock/bond allocation rules (25–75% range, 50/50 default, rebalancing) (Ch. 4).
3. Dollar-cost averaging guidance (Ch. 5).
4. Rules/guidance for when the market is at a high level (e.g., Ch. 3, 4, 5, 8, 20):
   allocation shifts, valuation caps, behavior.
5. Margin of safety principle (Ch. 20).
For each rule: exact threshold, chapter/page citation, and how it maps to code.
Show me RULES.md and wait for my approval before Step 2.

## Step 2 — Basic repo (after approval)
Python 3.11+. Keep it minimal and readable.

graham-screener/
├── CLAUDE.md            # Project rules: book-only, cite sources, no guessing
├── RULES.md             # Extracted rules with citations
├── README.md
├── config.yaml          # All thresholds (no magic numbers in code)
├── refs/                # Book (exists, read-only)
├── src/
│   ├── data/            # Data fetching + caching
│   ├── screener.py      # Defensive criteria filters
│   ├── market_level.py  # Detect "high market" per book's guidance
│   ├── allocation.py    # Stock/bond split + rebalance signal
│   └── dca.py           # Dollar-cost averaging schedule
├── tests/               # Unit tests per rule
└── outputs/             # Screen results (CSV)

## Requirements
- Screener: each criterion is its own function returning pass/fail + value,
  so the output shows WHY a stock passed/failed.
- Market-high logic: input market-level metric(s) the book references; output
  recommended stock % within 25–75% and any adjustments to DCA.
- DCA: fixed amount per period (configurable), split by allocation; output a schedule.
- Data: propose a free source that covers 10–20 yrs of earnings/dividends
  (e.g., SEC EDGAR XBRL). Flag where data history is insufficient for a rule.
- Tests: one test per rule with a hand-made fixture.
- Portfolio size in config (default $50,000).

## Constraints
- Plan first, then implement in small commits.
- No trading/broker integration. Output is screening + plan only.
- Don't add features not in the book.