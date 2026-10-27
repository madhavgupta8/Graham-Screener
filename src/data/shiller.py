"""Shiller ie_data.xls: CAPE, S&P price, earnings and dividend yields (M-1, M-2)."""
import re
from collections.abc import Callable
from urllib.parse import urljoin

import xlrd

from src.data.cache import DiskCache


def _num(x) -> float | None:
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, str):
        try:
            return float(x.strip())
        except ValueError:
            return None
    return None


def _month(x: float) -> str:
    """Shiller dates are year.MM decimals: 2025.1 is October 2025."""
    year = int(x)
    return f"{year:04d}-{round((x - year) * 100):02d}"


def parse_shiller_rows(rows: list[list], earnings_avg_years: int) -> dict:
    """Latest CAPE, price, earnings yield (avg of n years of E / latest P) and dividend yield (M-1, M-2)."""
    hi = next(i for i, r in enumerate(rows) if r and r[0] == "Date")
    header = [c.strip() if isinstance(c, str) else c for c in rows[hi]]
    missing = [n for n in ("P", "D", "E", "CAPE") if n not in header]
    if missing:
        raise ValueError(f"Shiller header row lacks column(s): {', '.join(missing)}")
    col = {name: header.index(name) for name in ("P", "D", "E", "CAPE")}
    data = [r for r in rows[hi + 1:] if r and _num(r[0]) is not None]

    def val(r, name):
        return _num(r[col[name]]) if len(r) > col[name] else None

    def last(name):
        for i in range(len(data) - 1, -1, -1):
            if val(data[i], name) is not None:
                return i
        raise ValueError(f"No numeric {name} in Shiller data")

    ic, ip, ie, idv = last("CAPE"), last("P"), last("E"), last("D")
    latest_p = val(data[ip], "P")
    es = [val(data[ie - 12 * k], "E") if ie - 12 * k >= 0 else None for k in range(earnings_avg_years)]
    ey = None if any(e is None for e in es) else (sum(es) / len(es)) / latest_p
    dv_p = val(data[idv], "P")
    return {
        "cape": val(data[ic], "CAPE"), "cape_month": _month(_num(data[ic][0])),
        "price": latest_p, "price_month": _month(_num(data[ip][0])),
        "earnings_yield": ey, "earnings_month": _month(_num(data[ie][0])),
        "dividend_yield": None if dv_p is None else val(data[idv], "D") / dv_p,
        "dividend_month": _month(_num(data[idv][0])),
    }


def find_xls_url(html: str, page_url: str) -> str:
    """First href containing ie_data.xls, made absolute."""
    m = re.search(r'href=["\']([^"\']*ie_data\.xls[^"\']*)["\']', html)
    if not m:
        raise ValueError("ie_data.xls link not found on Shiller page")
    href = m.group(1)
    return "https:" + href if href.startswith("//") else urljoin(page_url, href)


def fetch_shiller(cache: DiskCache, cfg: dict, fetch_bytes: Callable[[str], bytes],
                  fetch_text: Callable[[str], str]) -> dict:
    """Download (or read cached) ie_data.xls and parse the Data sheet (M-1, M-2)."""
    c = cfg["data"]["shiller"]
    url = find_xls_url(fetch_text(c["page_url"]), c["page_url"])
    raw = cache.get_raw(url, c["ttl_days"])
    if raw is None:
        raw = fetch_bytes(url)
        cache.put_raw(url, raw)
    sheet = xlrd.open_workbook(file_contents=raw).sheet_by_name("Data")
    rows = [sheet.row_values(i) for i in range(sheet.nrows)]
    return parse_shiller_rows(rows, cfg["market"]["earnings_avg_years"])
