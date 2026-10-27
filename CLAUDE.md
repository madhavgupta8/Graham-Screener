# CLAUDE.md

## Source of truth
`RULES.md` and `refs/` only. Don't guess; list unknowns as Open Questions in `RULES.md`.

## Cite rule IDs
Every function docstring names the rule ID and page (e.g. "C14-6, p. 349").

## No magic numbers
Thresholds go in `config.yaml`, never in code.

## No trading
Alpaca market-data endpoint only (`https://data.alpaca.markets`). No broker, order, position or account routes.

## Secrets
Never print or log `.env` values.
