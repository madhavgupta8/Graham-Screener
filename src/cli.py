"""Command line: screen / market / plan / check TICKER. Writes CSVs to outputs/. Not investment advice; no trading."""
import argparse
import csv
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from src.allocation import initial_split, next_rebalance_date, target_stock_pct
from src.config import load_config
from src.data.loader import build_clients, load_companies, load_market, load_peers
from src.data.shiller import fetch_shiller
from src.data.http import DataError
from src.dca import DcaRow, build_schedule, default_start
from src.management import assess_management, retained_start
from src.market_level import MarketAssessment, assess_market
from src.results import CriterionResult, Status
from src.screener import (ScreenRow, check_diversification, check_portfolio_earnings_yield, screen_company,
                          screen_universe)

OUT_DIR = Path("outputs")


def _cell(v):
    return "" if v is None else v


def _write(path, header: list[str], rows: list[list]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows([[_cell(v) for v in r] for r in rows])


def _rule_cols(rule: str) -> list[str]:
    return [f"{rule}_status", f"{rule}_value", f"{rule}_threshold", f"{rule}_note"]


def _rule_vals(r: CriterionResult) -> list:
    return [r.status, r.value, r.threshold, r.note]


def write_screen_csv(rows: list[ScreenRow], path) -> None:
    """One row per ticker with status/value/threshold/note for every rule (Q11 output)."""
    header = ["ticker", "name", "sector", "overall", "ch5_overall"]
    if rows:
        rule_ids = [r.rule_id for r in rows[0].results] + [r.rule_id for r in rows[0].info]
    else:
        rule_ids = []
    for rid in rule_ids:
        header += _rule_cols(rid)
    header += ["stability_index", "notes"]
    out = []
    for row in rows:
        line = [row.ticker, row.name, row.sector, row.overall, row.ch5_overall]
        for r in [*row.results, *row.info]:
            line += _rule_vals(r)
        out.append(line + [row.stability_index, "; ".join(row.notes)])
    _write(path, header, out)


def write_management_csv(results: list[CriterionResult], path) -> None:
    """Management checks MG-1a..MG-5b (RULES 5B): one row per check with its one-line summary."""
    _write(path, ["rule_id", "status", "value", "threshold", "summary"],
           [[r.rule_id, r.status, _cell(r.value), r.threshold, r.note] for r in results])


def write_portfolio_csv(results: list[CriterionResult], path) -> None:
    """Portfolio-level checks P-1 and C14-P1."""
    _write(path, ["rule", "status", "value", "threshold", "note"],
           [[r.rule_id, r.status, r.value, r.threshold, r.note] for r in results])


def write_market_csv(a: MarketAssessment, m, path) -> None:
    """Every market input with its source, then state, reasons, flags and info."""
    rows = [[name, getattr(m, name), m.sources.get(name, "")]
            for name in ("cape", "sp500_earnings_yield", "sp500_dividend_yield", "aaa_yield")]
    rows.append(["as_of", m.as_of.isoformat(), ""])
    rows.append(["state", a.state, ""])
    rows += [["reason", x, ""] for x in a.reasons]
    rows += [["flag", x, ""] for x in a.flags]
    rows += [[f"info:{k}", v, ""] for k, v in a.info.items()]
    _write(path, ["name", "value", "source"], rows)


def write_plan_csv(size, pct, stock_dollars, bond_dollars, per_holding, next_rebalance, state, path) -> None:
    """Allocation plan (A-1..A-3, P-1)."""
    _write(path, ["item", "value"], [
        ["portfolio_size", size], ["market_state", state], ["target_stock_pct", pct],
        ["initial_stock_dollars", stock_dollars], ["initial_bond_dollars", bond_dollars],
        ["per_holding_dollars", per_holding], ["next_rebalance_date", next_rebalance.isoformat()]])


def write_dca_csv(rows: list[DcaRow], path) -> None:
    """DCA schedule rows."""
    _write(path, ["date", "amount", "stock_amount", "bond_amount", "status", "note"],
           [[r.date.isoformat(), r.amount, r.stock_amount, r.bond_amount, r.status, r.note] for r in rows])


def read_tickers(path) -> list[str]:
    out = []
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def _market(cfg, clients, as_of):
    m = load_market(lambda: fetch_shiller(clients.cache, cfg, clients.fetch_bytes, clients.fetch_text),
                    clients.fred, cfg, as_of)
    return m, assess_market(m, cfg)


def _print_market(a: MarketAssessment, m) -> None:
    for name in ("cape", "sp500_earnings_yield", "sp500_dividend_yield", "aaa_yield"):
        print(f"{name}: {getattr(m, name)}  [{m.sources.get(name, '')}]")
    print(f"state: {a.state}")
    for x in [*a.reasons, *a.flags]:
        print(f"  - {x}")
    for k, v in a.info.items():
        print(f"  info {k}: {v}")


def _aaa(cfg, clients, as_of: date) -> float | None:
    """Moody's Aaa yield (Decision Q14) for C14-P1 and C14-P1s, p. 350; FRED only, no Shiller fetch."""
    return load_market(lambda: {}, clients.fred, cfg, as_of).aaa_yield


def run_screen(cfg, clients, as_of: date) -> tuple[list[ScreenRow], list[CriterionResult]]:
    """Screen the universe (C14-1..7, C5-2a..4b; informational C8-1, C14-7G, C14-P1s, C15-1) and
    check the PASS list (P-1, C14-P1, p. 350).

    Writes screen_{date}.csv and portfolio_{date}.csv; returns (rows, portfolio checks).
    """
    d = as_of.isoformat()
    tickers = read_tickers(cfg["screen"]["universe_file"])
    companies = load_companies(tickers, clients.edgar, clients.av, clients.alpaca, cfg)
    aaa = _aaa(cfg, clients, as_of)
    rows = screen_universe(companies, cfg, as_of.year, aaa)
    write_screen_csv(rows, OUT_DIR / f"screen_{d}.csv")
    passed = {r.ticker for r in rows if r.overall == Status.PASS}
    chosen = [c for c in companies if c.ticker in passed]
    portfolio = [check_diversification(len(chosen), cfg), check_portfolio_earnings_yield(chosen, aaa)]
    write_portfolio_csv(portfolio, OUT_DIR / f"portfolio_{d}.csv")
    return rows, portfolio


def run_check(cfg, clients, ticker: str, as_of: date) -> ScreenRow:
    """Every per-stock test for one ticker: C14-1..7, C5-2a..4b and the informational C8-1,
    C14-7G, C14-P1s and C15-1 (pp. 199-200, 349, 350, 390-391).

    C5-2b (p. 123) ranks the ticker against the universe file's companies in the same 2-digit SIC
    group (Decision Q4); peers come from EDGAR only. Also runs the management checks MG-1a..MG-5b
    (RULES 5B), which never change PASS. Writes check_{ticker}_{date}.csv and ..._management.csv.
    """
    ticker = ticker.strip().upper()
    if not re.fullmatch(cfg["web"]["ticker_pattern"], ticker):
        raise ValueError(f"'{ticker[:12]}' is not a valid ticker symbol")
    company = load_companies([ticker], clients.edgar, clients.av, clients.alpaca, cfg)[0]
    universe = [t for t in read_tickers(cfg["screen"]["universe_file"]) if t.upper() != ticker]
    peers = load_peers(universe, clients.edgar) if company.sic is not None else []
    row = screen_company(company, peers, cfg, as_of.year, _aaa(cfg, clients, as_of))
    row.cik = company.cik
    row.management = assess_management(company, peers, row.results, row.sector, cfg,
                                       _past_close(clients, company, cfg))
    write_screen_csv([row], OUT_DIR / f"check_{ticker}_{as_of.isoformat()}.csv")
    write_management_csv(row.management, OUT_DIR / f"check_{ticker}_{as_of.isoformat()}_management.csv")
    return row


def _past_close(clients, company, cfg) -> tuple[str, float] | None:
    """MG-2a (RULES 5B): Alpaca close on the cover-page share date `retained_years` ago; None if unavailable."""
    start = retained_start(company, cfg)
    if start is None:
        return None
    try:
        return clients.alpaca.close_on_or_after(company.ticker, start[1])
    except DataError:
        return None


def run_market(cfg, clients, as_of: date):
    """Market inputs and state (RULES 4C; M-2, M-3, M-4, M-5, M-12). Writes market_{date}.csv."""
    m, a = _market(cfg, clients, as_of)
    write_market_csv(a, m, OUT_DIR / f"market_{as_of.isoformat()}.csv")
    return m, a


@dataclass(frozen=True)
class Plan:
    """Allocation (A-1..A-3), per-holding dollars (P-1) and DCA schedule (DCA-1..DCA-5)."""
    size: float
    stock_pct: float
    stock_dollars: float
    bond_dollars: float
    per_holding: float
    next_rebalance: date
    schedule: list[DcaRow]


def run_plan(cfg, clients, as_of: date):
    """Market state -> target stock % (A-1, A-5, M-4) -> split, rebalance date (A-3) and DCA (DCA-1..5).

    Writes market, plan and dca CSVs; returns (market inputs, assessment, Plan).
    """
    d = as_of.isoformat()
    m, a = run_market(cfg, clients, as_of)
    size = cfg["portfolio"]["size"]
    pct = target_stock_pct(a.state, cfg)
    stock, bond = initial_split(size, pct)
    per_holding = stock / cfg["portfolio"]["target_issues"]
    nxt = next_rebalance_date(as_of, cfg)
    write_plan_csv(size, pct, stock, bond, per_holding, nxt, a.state, OUT_DIR / f"plan_{d}.csv")
    start = cfg["dca"]["start_date"] or default_start(as_of)
    if isinstance(start, str):
        start = date.fromisoformat(start)
    sched = build_schedule(start, a.state, pct, cfg)
    write_dca_csv(sched, OUT_DIR / f"dca_{d}.csv")
    return m, a, Plan(size, pct, stock, bond, per_holding, nxt, sched)


def cmd_screen(cfg, clients, as_of: date) -> None:
    rows, _ = run_screen(cfg, clients, as_of)
    for status, n in sorted(Counter(str(r.overall) for r in rows).items()):
        print(f"{status}: {n}")
    for r in rows:
        print(f"  {r.ticker}: {r.overall} (ch5: {r.ch5_overall})")


def cmd_check(cfg, clients, as_of: date, ticker: str) -> None:
    row = run_check(cfg, clients, ticker, as_of)
    print(f"{row.ticker} {row.name} [{row.sector}]: ch14 {row.overall}, ch5 {row.ch5_overall}")
    for r in [*row.results, *row.info]:
        print(f"  {r.rule_id}: {r.status}  value={r.value}  limit: {r.threshold}" + (f"  ({r.note})" if r.note else ""))
    for n in row.notes:
        print(f"  note: {n}")
    if row.management:
        print("  management (RULES 5B; does not change the result):")
        for r in row.management:
            print(f"    {r.rule_id}: {r.status}  {r.note}")


def cmd_market(cfg, clients, as_of: date) -> None:
    m, a = run_market(cfg, clients, as_of)
    _print_market(a, m)


def cmd_plan(cfg, clients, as_of: date) -> None:
    m, a, p = run_plan(cfg, clients, as_of)
    _print_market(a, m)
    print(f"target stock {p.stock_pct:.0%}: stock ${p.stock_dollars:,.0f}, bonds ${p.bond_dollars:,.0f}, "
          f"${p.per_holding:,.0f} per holding; next rebalance {p.next_rebalance}; DCA rows: {len(p.schedule)}")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m src.cli", description="Graham defensive-investor screener")
    p.add_argument("command", choices=["screen", "market", "plan", "check"])
    p.add_argument("ticker", nargs="?", help="ticker for the check command (all per-stock tests)")
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--as-of", type=date.fromisoformat, default=None)
    args = p.parse_args(argv)
    cfg = load_config(args.config)
    as_of = args.as_of or date.today()
    OUT_DIR.mkdir(exist_ok=True)
    try:
        clients = build_clients(cfg)
    except ValueError as e:
        raise SystemExit(str(e))
    if args.command == "check":
        if not args.ticker:
            p.error("check needs a ticker, e.g. python -m src.cli check KO")
        return cmd_check(cfg, clients, as_of, args.ticker)
    {"screen": cmd_screen, "market": cmd_market, "plan": cmd_plan}[args.command](cfg, clients, as_of)


if __name__ == "__main__":
    main()
