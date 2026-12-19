"""Tài khóa (MAI buổi 3, owner 19/12/2026): budget revenue and spending and budget-funded investment since January, from the same monthly
"Báo cáo tình hình kinh tế – xã hội" of Cục Thống kê as the other figures (market/leading.py, NSO_REPORT). One record a month in
data/fiscal.json, in nghìn tỷ đồng and %; a sentence the report does not have leaves its figures out (quarter reports give no investment
since January), never filled in."""

import json
import os
import re
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

from investment_agent.market.leading import NSO_REPORT, VN, MacroError, _plain, _report_month, _text, _vn_number, error_name

MAX_AGE_DAYS = 75  # as the other figures of the same report
_SHARE = (r"đạt (?:gần |khoảng |hơn )?([\d.,]+) nghìn tỷ đồng, bằng ([\d.,]+)% {plan} năm và (tăng|giảm) ([\d.,]+)% so với cùng kỳ năm trước")
# the month's own sentence comes first and the sum since January after it; a part of the total ("trong đó …") must not be read as the total
_REVENUE = re.compile(r"(?i)tổng thu ngân sách nhà nước (?:(?!tổng chi|trong đó|thu nội địa|dầu thô).){1,260}?" + _SHARE.format(plan="dự toán"))
_SPENDING = re.compile(r"(?i)tổng chi ngân sách nhà nước (?:(?!trong đó|thường xuyên|đầu tư|trả nợ).){1,260}?" + _SHARE.format(plan="dự toán"))
_INVEST = re.compile(r"(?i)vốn đầu tư thực hiện từ nguồn ngân sách nhà nước (?:tháng [^,;.]{1,12}? )?ước " + _SHARE.format(plan="kế hoạch")
                     + r"(?: \(cùng kỳ năm \d{4} bằng ([\d.,]+)%)?")


def _figures(m: re.Match, key: str, plan: str) -> dict[str, str]:
    grow = _vn_number(m.group(4)) * (-1 if m.group(3).lower() == "giảm" else 1)
    return {key: _plain(_vn_number(m.group(1))), f"{key}_{plan}": _plain(_vn_number(m.group(2))), f"{key}_cung_ky": _plain(grow)}


def parse_fiscal(text: str) -> dict[str, dict[str, str]]:
    """{month end: figures since January}; the newest report of a month wins."""
    out: dict[str, dict[str, str]] = {}
    for post in json.loads(text):
        nfc = lambda s: unicodedata.normalize("NFC", s)  # noqa: E731 — some reports type accents as separate marks
        title = nfc(_text((post.get("title") or {}).get("rendered") or "")).strip()
        month = _report_month(title) if title.lower().startswith("báo cáo tình hình kinh tế") else None
        if month is None or month.isoformat() in out:
            continue
        body = re.sub(r"\s+", " ", nfc(_text((post.get("content") or {}).get("rendered") or "")))
        row: dict[str, str] = {}
        if m := _REVENUE.search(body):
            row |= _figures(m, "thu", "du_toan")
        if m := _SPENDING.search(body):
            row |= _figures(m, "chi", "du_toan")
        if m := _INVEST.search(body):
            row |= _figures(m, "dau_tu", "ke_hoach")
            if m.group(5):
                row["dau_tu_ke_hoach_nam_truoc"] = _plain(_vn_number(m.group(5)))
        if row:
            out[month.isoformat()] = row
    if not out:
        raise MacroError("fiscal_unreadable")
    return out


class FiscalStore:
    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "fiscal.json"

    def _read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}

    def months(self) -> dict[str, dict[str, str]]:
        return self._read().get("months", {})

    def read_on(self) -> date | None:
        at = self._read().get("read_at")
        return datetime.fromisoformat(at).astimezone(VN).date() if at else None

    def upsert(self, months: dict[str, dict[str, str]]) -> None:
        kept = {**self.months(), **months}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"read_at": datetime.now(timezone.utc).isoformat(), "months": {k: kept[k] for k in sorted(kept)}},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.path)


def fiscal_sync(store: FiscalStore, *, get, today: date) -> str:
    """Once a day: the report comes out once a month."""
    if store.read_on() == today:
        return "ok"
    try:
        store.upsert(parse_fiscal(get(NSO_REPORT)))
        return "ok"
    except Exception as exc:
        return f"error:{error_name(exc)}"
