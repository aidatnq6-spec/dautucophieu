"""Nhãn đổi (Mùa báo cáo, spec 27/12/2026, phần 3): which Chất lượng báo cáo labels a year turned on or off against the year before. Both
years are worked out again from the stored figures, each cut at its own year's end; no state is kept. The labels that do not rest on the
year's figures (audit opinions, notices, filings, people, corrected figures) are not given to either side, so they never show as changed."""

import re

from investment_agent.valuation.quality import FINANCIAL, report_quality

_PERIOD = re.compile(r"^(\d{4})(-Q[1-4]|-\d{2}-\d{2})?$")


def up_to(record: dict | None, year: int) -> dict | None:
    """A stored record as it stood with figures up to the end of `year`: later periods and later dated entries are left out."""
    if record is None:
        return None
    out = {}
    for key, value in record.items():
        if isinstance(value, dict) and value and all(_PERIOD.match(str(p)) for p in value):
            value = {p: v for p, v in value.items() if int(p[:4]) <= year}
        elif isinstance(value, list) and value and all(isinstance(x, dict) and "date" in x for x in value):
            value = [x for x in value if int(x["date"][:4]) <= year]
        out[key] = value
    return out


def label_changes(record: dict | None, sector: str | None, year: int, *, statements: dict | None = None, ratios: dict | None = None,
                  bank: dict | None = None, year_end: dict | None = None) -> dict:
    """{"on", "off": [{"id", "label", "detail"}], "reason"}: labels assessed in both years whose state differs. record: the merged
    fundamentals; statements: the stored VNDirect statements (data/statements, or data/statements-financial for a financial ticker);
    year_end: the day the company's own year ends (audit_opinions.stored_fiscal_year_end), whose labels follow that year, not this one."""
    none = lambda reason: {"on": [], "off": [], "reason": reason}  # noqa: E731
    if year_end and sector not in FINANCIAL and (year_end["ngay"], year_end["thang"]) != (31, 12):
        return none(f"Năm tài chính kết thúc {year_end['ngay']:02d}/{year_end['thang']:02d}: nhãn theo năm đó, không so ở mùa này")
    annual = (record or {}).get("annual") or {}
    for y in (year, year - 1):
        if "profit" not in (annual.get(str(y)) or {}):
            return none(f"Chưa có số cả năm {y}")

    def signs(y: int) -> dict[str, dict]:
        cut = up_to(statements, y)
        own = {"statements": cut} if sector in FINANCIAL else {"quarters": cut}
        return {s["id"]: s for s in report_quality(up_to(record, y), sector, up_to(ratios, y), up_to({"q": bank}, y)["q"] if bank else None, **own)["signs"]}
    now, before = signs(year), signs(year - 1)
    changed = lambda to: [{"id": k, "label": s["label"], "detail": s["detail"]} for k, s in now.items()  # noqa: E731
                          if s.get("flag") is to and (before.get(k) or {}).get("flag") is (not to)]
    return {"on": changed(True), "off": changed(False), "reason": None}
