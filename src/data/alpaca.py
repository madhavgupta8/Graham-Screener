"""Alpaca market-data client: latest prices (/v2/stocks/snapshots) and one past daily close
(/v2/stocks/bars, MG-2a). Market-data routes only; no trading routes."""
from datetime import date, timedelta

from src.data.cache import DiskCache
from src.data.http import Fetch

ALLOWED_HOST = "https://data.alpaca.markets"


class AlpacaClient:
    def __init__(self, fetch: Fetch, cache: DiskCache, key: str, secret: str, cfg: dict):
        """Latest prices are never cached; past closes (MG-2a) are cached for history_ttl_days."""
        c = cfg["data"]["alpaca"]
        if not c["base_url"].startswith(ALLOWED_HOST):
            raise ValueError(f"Alpaca base_url must start with {ALLOWED_HOST} (market data only)")
        self.fetch, self.cache = fetch, cache
        self.base_url, self.feed, self.batch_size = c["base_url"].rstrip("/"), c["feed"], c["batch_size"]
        self.history_ttl = c.get("history_ttl_days", 0)
        self.lookahead = c.get("history_lookahead_days", 0)
        self.headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}

    @staticmethod
    def _price(snap: dict) -> float | None:
        for part, field in (("latestTrade", "p"), ("dailyBar", "c"), ("prevDailyBar", "c")):
            v = (snap.get(part) or {}).get(field)
            if v is not None:
                return float(v)
        return None

    def latest_prices(self, tickers: list[str]) -> dict[str, float]:
        """Latest price per ticker: latest trade, else daily close, else previous close (Q4 price input)."""
        out: dict[str, float] = {}
        for i in range(0, len(tickers), self.batch_size):
            batch = tickers[i:i + self.batch_size]
            url = f"{self.base_url}/v2/stocks/snapshots?symbols={','.join(batch)}&feed={self.feed}"
            data = self.fetch(url, self.headers)
            for sym in batch:
                price = self._price(data.get(sym) or {})
                if price is not None:
                    out[sym] = price
        return out

    def close_on_or_after(self, ticker: str, day: str) -> tuple[str, float] | None:
        """MG-2a (RULES 5B): first raw (unadjusted) daily close on or after `day` (ISO), within
        history_lookahead_days. Returns (bar date, close) or None if the IEX feed has no bar."""
        end = (date.fromisoformat(day) + timedelta(days=self.lookahead)).isoformat()
        url = (f"{self.base_url}/v2/stocks/bars?symbols={ticker}&timeframe=1Day&start={day}"
               f"&end={end}&feed={self.feed}&adjustment=raw&limit=1")
        data = self.cache.get(url, self.history_ttl)
        if data is None:
            data = self.fetch(url, self.headers)
            self.cache.put(url, data)
        bars = (data.get("bars") or {}).get(ticker) or []
        if not bars:
            return None
        return bars[0]["t"][:10], float(bars[0]["c"])
