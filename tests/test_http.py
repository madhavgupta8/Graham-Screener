import pytest

from src.data import http
from src.data.http import DataError, fetch_bytes, make_fetch


class FakeResp:
    def __init__(self, status=200, body=None, content=b"", text=""):
        self.status_code, self._body, self.content, self.text = status, body, content, text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise http.requests.HTTPError("boom with secret")

    def json(self):
        return self._body


def test_make_fetch_ok(monkeypatch):
    monkeypatch.setattr(http.requests, "get", lambda url, headers, timeout: FakeResp(body={"a": 1}))
    assert make_fetch()("https://x.com/q", {}) == {"a": 1}


def test_http_error_is_redacted(monkeypatch):
    monkeypatch.setattr(http.requests, "get", lambda url, headers, timeout: FakeResp(status=403))
    with pytest.raises(DataError) as e:
        make_fetch()("https://x.com/q?apikey=SECRET&a=1", {"Authorization": "TOKEN"})
    assert "SECRET" not in str(e.value) and "TOKEN" not in str(e.value) and "403" in str(e.value)


def test_fetch_bytes_error_is_redacted(monkeypatch):
    monkeypatch.setattr(http.requests, "get", lambda url, headers=None, timeout=None: FakeResp(status=500))
    with pytest.raises(DataError) as e:
        fetch_bytes("https://x.com/f?api_key=SECRET")
    assert "SECRET" not in str(e.value)


def test_non_json_body_is_redacted(monkeypatch):
    class Bad(FakeResp):
        def json(self):
            raise ValueError("secret in body")
    monkeypatch.setattr(http.requests, "get", lambda url, headers, timeout: Bad())
    with pytest.raises(DataError) as e:
        make_fetch()("https://x.com/q?apikey=SECRET", {})
    assert "SECRET" not in str(e.value) and "secret in body" not in str(e.value)
