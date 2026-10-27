"""HTTP helpers. Exceptions carry only the redacted URL, never headers or keys."""
import time
from collections.abc import Callable

import requests

from src.data.cache import redact_url

Fetch = Callable[[str, dict[str, str]], dict]


class DataError(Exception):
    """A data source could not be read."""


def _get(url: str, headers: dict[str, str] | None, timeout: float) -> requests.Response:
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
    except requests.RequestException as e:
        raise DataError(f"{type(e).__name__} for {redact_url(url)}") from None
    try:
        resp.raise_for_status()
    except requests.HTTPError:
        raise DataError(f"HTTP {resp.status_code} for {redact_url(url)}") from None
    return resp


def make_fetch(min_interval_s: float = 0.0, timeout: int = 30) -> Fetch:
    """Return a JSON fetcher that spaces consecutive calls by min_interval_s."""
    last = 0.0

    def fetch(url: str, headers: dict[str, str]) -> dict:
        nonlocal last
        wait = last + min_interval_s - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        last = time.monotonic()
        resp = _get(url, headers, timeout)
        try:
            return resp.json()
        except ValueError:
            raise DataError(f"Non-JSON response for {redact_url(url)}") from None

    return fetch


def fetch_bytes(url: str, timeout: int = 30) -> bytes:
    return _get(url, None, timeout).content


def fetch_text(url: str, timeout: int = 30) -> str:
    return _get(url, None, timeout).text
