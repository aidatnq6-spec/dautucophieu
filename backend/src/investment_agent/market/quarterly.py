"""GDP và CPI bình quân theo quý (MAI buổi 3, owner 19/12/2026), both against the same quarter a year before, from Cục Thống kê's quarter
reports (market/leading.py, NSO_REPORT). The report of a later quarter often revises the earlier ones ("cao hơn mức tăng 8,15% của quý I"), so the
newest report wins. data/quarterly.json keeps the quarters the page no longer lists."""

import json
import os
import re
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

from investment_agent.market.leading import NSO_REPORT, VN, MacroError, _plain, _report_month, _text, _vn_number, error_name

MAX_AGE_DAYS = 130  # from a quarter's end to the next quarter's report, with slack
_QUARTER = {"I": 1, "II": 2, "III": 3, "IV": 4}
_Q = r"quý (IV|III|II|I)"
_NOTE = r"(?:\s*\[\d+\])?"  # a footnote mark after a figure
_GDP = re.compile(rf"(?i)tổng sản phẩm trong nước \(GDP\) {_Q}/(\d{{4}}) .{{0,90}}?(tăng|giảm)(?: ước đạt| khoảng)? ([\d.,]+)%{_NOTE} so với cùng kỳ năm trước")
_REVISED = re.compile(rf"(?i)([\d,]+)%{_NOTE} của {_Q}\b(?!/)")
_CPI = re.compile(rf"(?i)(?:CPI bình quân {_Q}/(\d{{4}})|(?:bình quân|tính chung) {_Q}/(\d{{4}}), CPI) (tăng|giảm) ([\d.,]+)% so với (?:cùng kỳ năm trước|quý)")


def _signed(word: str, raw: str) -> str:
    return _plain(_vn_number(raw) * (-1 if word.lower() == "giảm" else 1))


def parse_quarters(text: str) -> dict[str, dict[str, str]]:
    """{"2026-Q3": {"gdp", "cpi"}}, % against the same quarter a year before; a figure a report does not have is left out."""
    out: dict[str, dict[str, str]] = {}
    for post in json.loads(text):  # newest first
        nfc = lambda s: unicodedata.normalize("NFC", s)  # noqa: E731
        title = nfc(_text((post.get("title") or {}).get("rendered") or "")).strip()
        if not title.lower().startswith("báo cáo tình hình kinh tế") or not re.search(r"(?i)\bquý\b", title) or _report_month(title) is None:
            continue
        body = re.sub(r"\s+", " ", nfc(_text((post.get("content") or {}).get("rendered") or "")))
        if m := _GDP.search(body):
            number, year = _QUARTER[m.group(1).upper()], m.group(2)
            out.setdefault(f"{year}-Q{number}", {}).setdefault("gdp", _signed(m.group(3), m.group(4)))
            rest = body[m.end():].split(". ", 1)[0]
            if "mức tăng" in rest:  # the earlier quarters of the year as this report revises them
                for raw, quarter in _REVISED.findall(rest.split("mức tăng", 1)[1]):
                    if _QUARTER[quarter.upper()] < number:
                        out.setdefault(f"{year}-Q{_QUARTER[quarter.upper()]}", {}).setdefault("gdp", _plain(_vn_number(raw)))
        if m := _CPI.search(body):
            quarter, year = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            out.setdefault(f"{year}-Q{_QUARTER[quarter.upper()]}", {}).setdefault("cpi", _signed(m.group(5), m.group(6)))
    if not out:
        raise MacroError("quarterly_unreadable")
    return {k: out[k] for k in sorted(out)}


class QuarterStore:
    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "quarterly.json"

    def _read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}

    def quarters(self) -> dict[str, dict[str, str]]:
        return self._read().get("quarters", {})

    def read_on(self) -> date | None:
        at = self._read().get("read_at")
        return datetime.fromisoformat(at).astimezone(VN).date() if at else None

    def upsert(self, quarters: dict[str, dict[str, str]]) -> None:
        kept = self.quarters()
        for key, row in quarters.items():
            kept[key] = {**kept.get(key, {}), **row}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"read_at": datetime.now(timezone.utc).isoformat(), "quarters": {k: kept[k] for k in sorted(kept)}}, indent=1),
                       encoding="utf-8")
        os.replace(tmp, self.path)


def quarterly_sync(store: QuarterStore, *, get, today: date) -> str:
    """Once a day: the figures come out once a quarter."""
    if store.read_on() == today:
        return "ok"
    try:
        store.upsert(parse_quarters(get(NSO_REPORT)))
        return "ok"
    except Exception as exc:
        return f"error:{error_name(exc)}"


def quarter_end(key: str) -> date:
    year, quarter = int(key[:4]), int(key[-1])
    return date(year, quarter * 3, 31 if quarter in (1, 4) else 30)
