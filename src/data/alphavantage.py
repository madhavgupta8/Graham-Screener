"""Alpha Vantage DIVIDENDS client (C14-4 p. 348 / C5-3 p. 115 dividend record). Keys never reach cache files, notes or exceptions."""
import json
import time
from collections.abc import Callable
from datetime import date

from src.data.cache import DiskCache
from src.data.http import Fetch

URL = "https://www.alphavantage.co/query?function=DIVIDENDS&symbol={ticker}&apikey={key}"
LIMIT_NOTE = "Alpha Vantage daily limit reached; rerun tomorrow"


class AlphaVantageClient:
    def __init__(self, fetch: Fetch, cache: DiskCache, api_key: str, cfg: dict,
                 sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic,
                 today: Callable[[], date] = date.today):
        c = cfg["data"]["alphavantage"]
        self.fetch, self.cache, self.key = fetch, cache, api_key
        self.ttl_days, self.daily_limit = c["ttl_days"], c["daily_limit"]
        self.coverage_start, self.min_interval_s = c["dividend_coverage_start"], c["min_interval_s"]
        self.sleep, self.clock, self.today = sleep, clock, today
        self._last: float | None = None
        self._budget_path = cache.root / "av_budget.json"

    def _read_budget(self) -> dict:
        try:
            return json.loads(self._budget_path.read_text())
        except (OSError, ValueError):
            return {}

    def _redact(self, message: str) -> str:
        return message.replace(self.key, "***") if self.key else message

    def _parse(self, payload: dict) -> tuple[dict[int, float], int | None, None]:
        """Sum `amount` by ex-dividend year (C14-4, p. 348; C5-3, p. 115)."""
        data = payload["data"]
        by_year: dict[int, float] = {}
        for row in data:
            year = int(row["ex_dividend_date"][:4])
            by_year[year] = by_year.get(year, 0.0) + float(row["amount"])
        return by_year, (self.coverage_start if data else None), None

    def dividends_by_year(self, ticker: str) -> tuple[dict[int, float], int | None, str | None]:
        """Return (dividends summed by ex-date year, coverage start year, error note) (C14-4, p. 348; C5-3, p. 115)."""
        url = URL.format(ticker=ticker, key=self.key)
        cached = self.cache.get(url, self.ttl_days)
        if cached is not None:
            return self._parse(cached)
        budget, day = self._read_budget(), self.today().isoformat()
        if budget.get(day, 0) >= self.daily_limit:
            return {}, None, LIMIT_NOTE
        if self._last is not None:
            elapsed = self.clock() - self._last
            if elapsed < self.min_interval_s:
                self.sleep(self.min_interval_s - elapsed)
        budget[day] = budget.get(day, 0) + 1
        self.cache.root.mkdir(parents=True, exist_ok=True)
        self._budget_path.write_text(json.dumps(budget))
        self._last = self.clock()  # recorded before the call so a raising fetch still spaces the next one
        payload = self.fetch(url, {})
        self._last = self.clock()
        if not isinstance(payload, dict) or "Information" in payload or "Note" in payload or "data" not in payload:
            msg = (payload.get("Information") or payload.get("Note")) if isinstance(payload, dict) else None
            return {}, None, self._redact(str(msg or "Alpha Vantage response had no dividend data"))
        try:
            parsed = self._parse(payload)
        except (ValueError, KeyError, TypeError, AttributeError):
            return {}, None, "Alpha Vantage payload could not be parsed"
        self.cache.put(url, payload)
        return parsed
