"""FRED client: Moody's Aaa corporate bond yield (M-3 rate input)."""
from src.data.cache import DiskCache
from src.data.http import Fetch

URL = ("https://api.stlouisfed.org/fred/series/observations?series_id={series}&api_key={key}"
       "&file_type=json&sort_order=desc&limit=12")


class FredClient:
    def __init__(self, fetch: Fetch, cache: DiskCache, api_key: str, cfg: dict):
        c = cfg["data"]["fred"]
        self.fetch, self.cache, self.key = fetch, cache, api_key
        self.series_id, self.ttl_days = c["series_id"], c["ttl_days"]

    @staticmethod
    def _latest(payload: dict) -> tuple[float, str] | None:
        for obs in payload.get("observations", []):
            try:
                return float(obs["value"]) / 100, obs["date"]
            except (ValueError, KeyError, TypeError):
                continue  # "." means no value
        return None

    def aaa_yield(self) -> tuple[float | None, str]:
        """Latest usable Aaa yield as a decimal (6.03 -> 0.0603) and its date; (None, "") if none."""
        url = URL.format(series=self.series_id, key=self.key)
        payload = self.cache.get(url, self.ttl_days)
        if payload is None:
            payload = self.fetch(url, {})
            if self._latest(payload) is not None:  # never cache a response without a usable value
                self.cache.put(url, payload)
        return self._latest(payload) or (None, "")
