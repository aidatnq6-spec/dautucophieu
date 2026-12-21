"""Nhập khẩu dược theo tháng from Cục Hải quan (customs.gov.vn), for Chuỗi giá trị Dược phẩm (owner, 21/12/2026).

The statistics page lists each release through its own API (the list of recent releases, about a year and a half); each month's
"Nhập khẩu hàng hóa tháng MM/YYYY" is a preliminary (sơ bộ) PDF on files.customs.gov.vn whose rows give the month's value in USD, the
year so far, and two percentages. Two rows are kept as monthly series dated to the month's end: "Nguyên phụ liệu dược phẩm" and
"Dược phẩm". Each month is read once from its own table and not revised later. The final (chính thức) files link to the customs
network inside and cannot be fetched. robots.txt of www.customs.gov.vn allows all (checked 21/12/2026); files.customs.gov.vn has none.
"""

from __future__ import annotations

import calendar
import json
import re
import time
from datetime import date
from decimal import Decimal
from typing import Callable

from .leading import CUSTOMS_SERIES, MacroError, MacroStore

CUSTOMS_RELEASES = "https://www.customs.gov.vn/bridge?url=/customs/api/GetFEItemTKHQ"
RELEASES_BODY = {"ma": 0, "top": 10, "chuyen_muc_id": -2, "moi_cong_bo_id": 0, "skip": 0, "take": 200, "language": "TIENG_VIET"}
FILES_HOST = "https://files.customs.gov.vn/"
ROWS = dict(zip(CUSTOMS_SERIES, ("Nguyên phụ liệu dược phẩm", "Dược phẩm")))
PER_RUN = 24  # a first run fills the listed months (about a year and a half); later runs read one new month

_TITLE = re.compile(r"^Nhập khẩu hàng hóa tháng\s+(\d{1,2})/(\d{4})$")
_MONTH = re.compile(r"Tháng (\d{1,2}) năm (\d{4})")
_GROUPED = r"\d{1,3}(?:\.\d{3})+"


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def parse_release_list(text: str) -> dict[date, str]:
    """Each month's import table on the public file host, by the month's end; a month listed twice keeps the first (the newer upload)."""
    found: dict[date, str] = {}
    for item in (json.loads(text).get("d") or {}).get("arrTTMoiCongBo") or []:
        m = _TITLE.match(re.sub(r"\s+", " ", item.get("TIEU_DE") or "").strip())
        url = item.get("FILE_SO_BO") or ""
        if m and url.startswith(FILES_HOST):
            found.setdefault(_month_end(int(m.group(2)), int(m.group(1))), url)
    if not found:
        raise MacroError("customs_releases_unreadable")
    return found


def parse_monthly_imports(text: str) -> dict[str, tuple[date, str]]:
    """Both pharma rows of a monthly import table: the month's value in USD, checked against the year so far beside it."""
    month = _MONTH.search(text)
    if "NHẬP KHẨU HÀNG HÓA THEO THÁNG" not in text or not month:
        raise MacroError("customs_table_unreadable")
    day = _month_end(int(month.group(2)), int(month.group(1)))
    out = {}
    for key, name in ROWS.items():
        row = re.search(rf"(?m)^\s*\d+\s+{re.escape(name)}\s+USD\s+({_GROUPED})\s+({_GROUPED})", text)
        if not row:
            raise MacroError("customs_row_missing")
        value, so_far = (Decimal(g.replace(".", "")) for g in row.groups())
        if value > so_far:  # the month cannot exceed the year so far: the columns were misread
            raise MacroError("customs_row_misread")
        out[key] = (day, str(value))
    return out


def _pdf_text(data: bytes) -> str:
    from investment_agent.insights.pdf import extract_pages
    return "\n".join(extract_pages(data, max_pages=5))


def fetch_customs_imports(store: MacroStore, *, post: Callable[[str, dict], str], get_bytes: Callable[[str], bytes],
                          text_of: Callable[[bytes], str] = _pdf_text, sleep: Callable[[float], None] = time.sleep,
                          per_run: int = PER_RUN) -> dict[str, str]:
    """Reads each listed month not yet kept, newest first, at most per_run tables; a table that fails is reported and the rest kept."""
    try:
        months = parse_release_list(post(CUSTOMS_RELEASES, RELEASES_BODY))
    except Exception as exc:  # noqa: BLE001 - reported per series
        return {k: f"error:{type(exc).__name__}" for k in ROWS}
    kept = {o["date"] for o in store.read(next(iter(ROWS)))} & {o["date"] for o in store.read(list(ROWS)[1])}
    error = None
    for day in sorted((d for d in months if d.isoformat() not in kept), reverse=True)[:per_run]:
        try:
            rows = parse_monthly_imports(text_of(get_bytes(months[day])))
            if any(d != day for d, _ in rows.values()):
                raise MacroError("customs_month_mismatch")
            for key, point in rows.items():
                store.upsert(key, [point], entry="auto", source_url=months[day])
        except Exception as exc:  # noqa: BLE001 - one month's table; the others are still read
            error = error or f"error:{type(exc).__name__}"
        sleep(1)
    return {k: error or "ok" for k in ROWS}
