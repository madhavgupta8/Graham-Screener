"""On-disk cache keyed by the redacted URL, so API keys never reach filenames or contents."""
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_SECRET_PARAMS = {"apikey", "api_key"}


def redact_url(url: str) -> str:
    """Drop apikey/api_key query params (case-insensitive) and sort the rest (global constraint: secrets)."""
    parts = urlsplit(url)
    kept = sorted((k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                  if k.lower() not in _SECRET_PARAMS)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(kept), ""))


class DiskCache:
    """JSON and raw-bytes cache; entries older than ttl_days are treated as missing."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def _base(self, url: str) -> Path:
        return self.root / hashlib.sha256(redact_url(url).encode()).hexdigest()

    def _write(self, url: str, suffix: str, data: bytes) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        base = self._base(url)
        base.with_suffix(suffix).write_bytes(data)
        base.with_suffix(suffix + ".meta").write_text(json.dumps({"stored_at": time.time()}))

    def _read(self, url: str, suffix: str, ttl_days: float) -> bytes | None:
        base = self._base(url)
        path, meta = base.with_suffix(suffix), base.with_suffix(suffix + ".meta")
        if not path.is_file() or not meta.is_file():
            return None
        try:
            stored_at = json.loads(meta.read_text())["stored_at"]
        except (ValueError, KeyError):
            return None
        if time.time() - stored_at > ttl_days * 86400:
            return None
        return path.read_bytes()

    def get(self, url: str, ttl_days: float) -> dict | None:
        raw = self._read(url, ".json", ttl_days)
        return None if raw is None else json.loads(raw)

    def put(self, url: str, payload: dict) -> None:
        self._write(url, ".json", json.dumps(payload).encode())

    def get_raw(self, url: str, ttl_days: float) -> bytes | None:
        return self._read(url, ".bin", ttl_days)

    def put_raw(self, url: str, data: bytes) -> None:
        self._write(url, ".bin", data)
