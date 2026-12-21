"""Monthly trade figures from Cục Hải quan (customs.gov.vn) for Chuỗi giá trị (owner, 21/12/2026).

The statistics page lists each release through its own API (the list of recent releases, about a year and a half); each month's
"Nhập khẩu hàng hóa tháng MM/YYYY" and "Xuất khẩu hàng hóa tháng MM/YYYY" is a preliminary (sơ bộ) PDF on files.customs.gov.vn. A row in
USD gives the month's value and the year so far; a row in tonnes gives the month's tonnes and value and the year's, then percentages.
The series below are kept monthly, dated to the month's end: a value in USD, tonnes, or the average price (the month's value over its
tonnes, USD a tonne). Each month is read once from its own table and not revised later. The final (chính thức) files link to the customs
network inside and cannot be fetched. robots.txt of www.customs.gov.vn allows all (checked 21/12/2026); files.customs.gov.vn has none.
"""

from __future__ import annotations

import calendar
import json
import re
import time
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable

from .leading import CUSTOMS_SERIES, MacroError, MacroStore

CUSTOMS_RELEASES = "https://www.customs.gov.vn/bridge?url=/customs/api/GetFEItemTKHQ"
# moi_cong_bo_id -1 leaves the list of recent releases out of the answer (checked live, 21/12/2026)
RELEASES_BODY = {"ma": 0, "top": 10, "chuyen_muc_id": -2, "moi_cong_bo_id": 0, "skip": 0, "take": 200, "language": "TIENG_VIET"}
FILES_HOST = "https://files.customs.gov.vn/"
# series → (table: n imports, x exports; the row's name; what is kept: value in USD, tonnes, or price in USD a tonne)
SERIES = {"vn_import_pharma_inputs": ("n", "Nguyên phụ liệu dược phẩm", "value"), "vn_import_pharma": ("n", "Dược phẩm", "value"),
          "vn_import_steel_qty": ("n", "Sắt thép các loại", "tonnes"), "vn_import_plastic_price": ("n", "Chất dẻo nguyên liệu", "price"),
          "vn_export_garment": ("x", "Hàng dệt, may", "value"), "vn_export_steel_qty": ("x", "Sắt thép các loại", "tonnes"),
          "vn_export_rubber_qty": ("x", "Cao su", "tonnes"), "vn_export_fertiliser_qty": ("x", "Phân bón các loại", "tonnes"),
          "vn_import_coal_price": ("n", "Than các loại", "price")}
assert set(SERIES) == set(CUSTOMS_SERIES)
PER_RUN = 48  # a first run fills the listed months of both tables (about a year and a half); later runs read one new month of each
# A series whose newest month is older than this is reported stale (the Vĩ mô table's "cũ", owner 21/12/2026): two releases missed.
MAX_AGE_DAYS = 75
VN_TZ = timezone(timedelta(hours=7))

_TITLE = re.compile(r"^(Nhập|Xuất) khẩu hàng hóa tháng\s+(\d{1,2})/(\d{4})$")
_HEADER = {"n": "NHẬP KHẨU HÀNG HÓA THEO THÁNG", "x": "XUẤT KHẨU HÀNG HÓA THEO THÁNG"}
_MONTH = re.compile(r"Tháng (\d{1,2}) năm (\d{4})")
_GROUPED = r"\d{1,3}(?:\.\d{3})+"


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


# Each month's table comes out sơ bộ early the next month, may be điều chỉnh months later and chính thức about a year and a half on
# (owner, 21/12/2026: the best one out replaces the figure kept). A release not yet out links into the customs network.
RELEASES = (("FILE_CHINH_THUC", "chinh_thuc"), ("FILE_DIEU_CHINH", "dieu_chinh"), ("FILE_SO_BO", "so_bo"))
_RANK = {ban: i for i, (_, ban) in enumerate(RELEASES)}


def parse_releases(text: str) -> dict[tuple[str, date], tuple[str, str]]:
    """Each month's import and export table on the public file host, by table and the month's end: the best release out (chính thức,
    then điều chỉnh, then sơ bộ) and which it is; a month listed twice keeps the better, or the first (the newer upload)."""
    found: dict[tuple[str, date], tuple[str, str]] = {}
    for item in (json.loads(text).get("d") or {}).get("arrTTMoiCongBo") or []:
        m = _TITLE.match(re.sub(r"\s+", " ", item.get("TIEU_DE") or "").strip())
        best = next(((item.get(field) or "", ban) for field, ban in RELEASES if (item.get(field) or "").startswith(FILES_HOST)), None)
        if not m or best is None:
            continue
        key = ("n" if m.group(1) == "Nhập" else "x", _month_end(int(m.group(3)), int(m.group(2))))
        if key not in found or _RANK[best[1]] < _RANK[found[key][1]]:
            found[key] = best
    if not found:
        raise MacroError("customs_releases_unreadable")
    return found


def parse_release_list(text: str) -> dict[tuple[str, date], str]:
    """The best public table of each month, by table and the month's end."""
    return {key: url for key, (url, _) in parse_releases(text).items()}


def _number(raw: str) -> Decimal:
    return Decimal(raw.replace(".", ""))


def parse_monthly_rows(text: str) -> tuple[str, date, dict[str, str], dict[str, str]]:
    """The table's kind, its month's end, every series it carries and, for a row gone or misread, the reason against that series alone;
    each month's figure is checked against the year so far beside it."""
    kind = next((k for k, header in _HEADER.items() if header in text), None)
    month = _MONTH.search(text)
    if kind is None or not month:
        raise MacroError("customs_table_unreadable")
    out, problems = {}, {}
    for key, (table, name, measure) in SERIES.items():
        if table != kind:
            continue
        unit = "USD" if measure == "value" else "Tấn"
        numbers = rf"({_GROUPED})\s+({_GROUPED})" + (rf"\s+({_GROUPED})\s+({_GROUPED})" if unit == "Tấn" else "")
        row = re.search(rf"(?m)^\s*\d+\s+{re.escape(name)}\s+{unit}\s+{numbers}", text)
        if not row:
            problems[key] = "customs_row_missing"
            continue
        figures = [_number(g) for g in row.groups()]
        if unit == "USD":
            value, so_far = figures
            if value > so_far:  # the month cannot exceed the year so far: the columns were misread
                problems[key] = "customs_row_misread"
            else:
                out[key] = str(value)
            continue
        tonnes, value, tonnes_so_far, value_so_far = figures
        if tonnes > tonnes_so_far or value > value_so_far or tonnes <= 0:
            problems[key] = "customs_row_misread"
            continue
        out[key] = str(tonnes) if measure == "tonnes" else str((value / tonnes).quantize(Decimal("0.01"), ROUND_HALF_UP))
    return kind, _month_end(int(month.group(2)), int(month.group(1))), out, problems


def parse_monthly_table(text: str) -> tuple[str, date, dict[str, str]]:
    """The whole table, or MacroError naming the first row gone or misread."""
    kind, day, out, problems = parse_monthly_rows(text)
    if problems:
        raise MacroError(next(iter(problems.values())))
    return kind, day, out


def _pdf_text(data: bytes) -> str:
    from investment_agent.insights.pdf import extract_pages
    return "\n".join(extract_pages(data, max_pages=5))


def fetch_customs_imports(store: MacroStore, *, post: Callable[[str, dict], str], get_bytes: Callable[[str], bytes],
                          text_of: Callable[[bytes], str] = _pdf_text, sleep: Callable[[float], None] = time.sleep,
                          per_run: int = PER_RUN, today: date | None = None) -> dict[str, str]:
    """Reads each listed table whose month some of its series lack, newest first, at most per_run tables; a table that fails is
    reported against its own series, a row gone or misread against its own series alone, and the rest kept. A series still without a
    month in MAX_AGE_DAYS after the run is reported stale. Errors carry the reason (customs_…) for Nhắc lỗi nguồn (owner, 21/12/2026)."""
    today = today or datetime.now(VN_TZ).date()
    try:
        tables = parse_releases(post(CUSTOMS_RELEASES, RELEASES_BODY))
    except Exception as exc:  # noqa: BLE001 - reported per series
        return {k: f"error:{_reason(exc)}" for k in SERIES}
    kept = {k: {o["date"]: o.get("source_url") for o in store.read(k)} for k in SERIES}

    def complete(kind: str, day: date) -> bool:  # every series of the table holds this month from the best release out
        return all(kept[k].get(day.isoformat()) == tables[(kind, day)][0] for k, (table, _, _) in SERIES.items() if table == kind)

    errors: dict[str, str] = {}  # by table kind, or by series for one row
    for kind, day in sorted((t for t in tables if not complete(*t)), key=lambda t: (t[1], t[0]), reverse=True)[:per_run]:
        try:
            url, ban = tables[(kind, day)]
            got_kind, got_day, rows, problems = parse_monthly_rows(text_of(get_bytes(url)))
            if (got_kind, got_day) != (kind, day):
                raise MacroError("customs_month_mismatch")
            for key, value in rows.items():
                store.upsert(key, [(day, value)], entry="auto", source_url=url, extra={"ban": ban})
            for key, reason in problems.items():
                errors.setdefault(key, f"error:{reason}")
        except Exception as exc:  # noqa: BLE001 - one table; the others are still read
            errors.setdefault(kind, f"error:{_reason(exc)}")
        sleep(1)
    out = {k: errors.get(table) or errors.get(k) or "ok" for k, (table, _, _) in SERIES.items()}
    for k, status in out.items():
        newest = max((o["date"] for o in store.read(k)), default=None)
        if status == "ok" and (newest is None or (today - date.fromisoformat(newest)).days > MAX_AGE_DAYS):
            out[k] = "error:customs_stale"
    return out


def _reason(exc: Exception) -> str:
    return str(exc) if isinstance(exc, MacroError) and str(exc).startswith("customs_") else type(exc).__name__
