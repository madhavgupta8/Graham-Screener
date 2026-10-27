"""Alpaca market-data client: latest prices only, via /v2/stocks/snapshots. No trading routes."""
from src.data.cache import DiskCache
from src.data.http import Fetch

ALLOWED_HOST = "https://data.alpaca.markets"


class AlpacaClient:
    def __init__(self, fetch: Fetch, cache: DiskCache, key: str, secret: str, cfg: dict):
        """`cache` is accepted for signature symmetry only; prices are never cached."""
        c = cfg["data"]["alpaca"]
        if not c["base_url"].startswith(ALLOWED_HOST):
            raise ValueError(f"Alpaca base_url must start with {ALLOWED_HOST} (market data only)")
        self.fetch, self.cache = fetch, cache
        self.base_url, self.feed, self.batch_size = c["base_url"].rstrip("/"), c["feed"], c["batch_size"]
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
