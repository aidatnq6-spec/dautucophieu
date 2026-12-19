"""Lãi suất điều hành và dự trữ bắt buộc (MAI buổi 3, owner 19/12/2026): the refinancing and discount rates and the reserve requirement in đồng,
from two pages of the State Bank (robots.txt allows all). data/policy-rates.json keeps one record per decision, as published. Both change
rarely, so the rates are read once a day and the reserve table once a week: NHNN refuses a machine that asks too often (19/12/2026)."""

import json
import os
import re
import unicodedata
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from investment_agent.market.leading import VN, MacroError, _plain, _text, _vn_number, error_name

SBV_RATES = "https://sbv.gov.vn/vi/l%C3%A3i-su%E1%BA%A5t1"
SBV_RESERVE = "https://sbv.gov.vn/vi/d%E1%BB%B1-tr%E1%BB%AF-b%E1%BA%AFt-bu%E1%BB%99c"
RESERVE_EVERY_DAYS = 7
MAX_AGE_DAYS = 7  # a failed read is late, not stale, while the last one is this recent
_NAMES = {"lãi suất tái cấp vốn": "refinancing", "lãi suất tái chiết khấu": "discount"}
_DAY = r"(\d{1,2})/(\d{1,2})/(\d{4})"


def _iso(m: re.Match) -> str:
    return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()


def _rows(page: str) -> list[list[str]]:
    page = unicodedata.normalize("NFC", page)
    return [[re.sub(r"\s+", " ", _text(c)).strip() for c in re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", tr)]
            for tr in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", page)]


def parse_policy_rates(page: str) -> dict[str, dict[str, str]]:
    out = {}
    for cells in _rows(page):
        key = _NAMES.get(cells[0].lower()) if len(cells) == 4 else None
        if key is None:
            continue
        value, decided, applied = re.fullmatch(r"([\d.,]+)\s*%", cells[1]), re.search(_DAY, cells[2]), re.fullmatch(_DAY, cells[3])
        if not value or not decided or not applied or not 0 < _vn_number(value.group(1)) <= Decimal(30):
            raise MacroError("sbv_rates_unreadable")
        out[key] = {"value": _plain(_vn_number(value.group(1))), "decision": cells[2], "decided": _iso(decided), "applied": _iso(applied)}
    if set(out) != set(_NAMES.values()):
        raise MacroError("sbv_rates_unreadable")
    return out


def parse_reserve(page: str) -> dict:
    """The table's two đồng columns word for word (a group may read "Theo quy định của Chính phủ")."""
    text = re.sub(r"\s+", " ", unicodedata.normalize("NFC", _text(page)))
    decision = re.search(rf"(?i)theo văn bản số\s+(\S+ ngày {_DAY})", text)
    applied = re.search(rf"(?i)áp dụng từ ngày\s+{_DAY}", text)
    rows = [{"nhom": re.sub(r"^\d+\s*\.\s*", "", c[0]), "vnd_duoi_12_thang": c[1], "vnd_tu_12_thang": c[2]}
            for c in _rows(page) if len(c) == 6 and re.match(r"\d+\s*\.", c[0])]
    if not decision or not applied or not rows:
        raise MacroError("sbv_reserve_unreadable")
    return {"decision": decision.group(1), "applied": _iso(applied), "rows": rows}


class PolicyRateStore:
    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "policy-rates.json"

    def read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}

    def read_on(self, what: str) -> date | None:
        at = self.read().get(f"{what}_read_at")
        return datetime.fromisoformat(at).astimezone(VN).date() if at else None

    def add(self, what: str, records: dict[str, dict]) -> None:
        """what: "rates" or "reserve"; a record the same as the last one of its name is not repeated."""
        saved = self.read()
        for key, record in records.items():
            if (saved.get(key) or [None])[-1] != record:
                saved[key] = [*saved.get(key, []), record]
        saved[f"{what}_read_at"] = datetime.now(timezone.utc).isoformat()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.path)


def policy_rates_sync(store: PolicyRateStore, *, get, today: date) -> str:
    result = "ok"
    for what, url, every, parse in (("rates", SBV_RATES, 1, parse_policy_rates), ("reserve", SBV_RESERVE, RESERVE_EVERY_DAYS, lambda p: {"reserve": parse_reserve(p)})):
        last = store.read_on(what)
        if last is not None and (today - last).days < every:
            continue
        try:
            store.add(what, parse(get(url)))
        except Exception as exc:
            result = f"error:{error_name(exc)}"
    return result
