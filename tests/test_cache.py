import time

from src.data.cache import DiskCache, redact_url


def test_redact_url_strips_keys():
    u = "https://x.com/q?symbol=KO&apikey=SECRET&function=DIVIDENDS"
    assert "SECRET" not in redact_url(u) and "symbol=KO" in redact_url(u)


def test_redact_url_case_insensitive_and_sorted():
    r = redact_url("https://x.com/q?z=1&API_KEY=S&a=2&ApiKey=T")
    assert r == "https://x.com/q?a=2&z=1"


def test_cache_filename_has_no_secret(tmp_path):
    c = DiskCache(tmp_path); c.put("https://x.com/q?api_key=SECRET", {"a": 1})
    assert all("SECRET" not in p.name for p in tmp_path.rglob("*"))
    assert all("SECRET" not in p.read_text() for p in tmp_path.rglob("*") if p.is_file())


def test_cache_roundtrip_ignores_key(tmp_path):
    c = DiskCache(tmp_path / "new")
    c.put("https://x.com/q?a=1&apikey=K1", {"a": 1})
    assert c.get("https://x.com/q?apikey=K2&a=1", 1) == {"a": 1}


def test_cache_ttl_expiry(tmp_path, monkeypatch):
    c = DiskCache(tmp_path)
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now)
    c.put("https://x.com/q", {"a": 1})
    assert c.get("https://x.com/q", 7) == {"a": 1}
    monkeypatch.setattr(time, "time", lambda: now + 6 * 86400)
    assert c.get("https://x.com/q", 7) == {"a": 1}
    monkeypatch.setattr(time, "time", lambda: now + 8 * 86400)
    assert c.get("https://x.com/q", 7) is None


def test_cache_raw_roundtrip_and_expiry(tmp_path, monkeypatch):
    c = DiskCache(tmp_path)
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now)
    c.put_raw("https://x.com/f.xls?apikey=S", b"\x00\x01")
    assert c.get_raw("https://x.com/f.xls", 1) == b"\x00\x01"
    monkeypatch.setattr(time, "time", lambda: now + 2 * 86400)
    assert c.get_raw("https://x.com/f.xls", 1) is None


def test_cache_miss(tmp_path):
    assert DiskCache(tmp_path).get("https://x.com/none", 1) is None
