"""Giá vàng miếng SJC cuối mỗi năm và từng ngày (owner, 26/12/2026): the year ends 2009–2025 were checked by hand between two public sources and are kept in
config/sjc-year-end.json with each page's address; the days come once a day from CafeF's public history (robots.txt allows all; about two years kept there) into
data/macro/sjc-daily.json, where a day once read stays. A later year closes with its last day from 22 December; without one it has no figure."""

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

from investment_agent.domain.pinned import CONFIG_DIR
from investment_agent.market.vn_gdp import _read, _write, default_get

URL = "https://cafef.vn/du-lieu/Ajax/ajaxgoldpricehistory.ashx?index=all"
FILE = ("macro", "sjc-daily.json")
VN = ZoneInfo("Asia/Ho_Chi_Minh")
LATE = "12-22"


def _days(data_dir: Path) -> dict[str, dict]:
    return _read(Path(data_dir).joinpath(*FILE), {"days": {}})["days"]


def sjc_days(data_dir: Path) -> dict[str, dict]:
    """Day → {sell, buy}, đồng a lượng."""
    return _days(data_dir)


def gold_days(data_dir: Path) -> dict[str, str]:
    """Day → the selling price, đồng a lượng."""
    return {d: p["sell"] for d, p in _days(data_dir).items()}


def gold_year_ends(data_dir: Path) -> dict[int, dict]:
    """Year → {sell, buy}, đồng a lượng: what a buyer pays and what a seller gets."""
    checked = {r["year"]: {"sell": r["sell"], "buy": r["buy"]} for r in json.loads((CONFIG_DIR / "sjc-year-end.json").read_text(encoding="utf-8"))["years"]}
    read = {int(d[:4]): p for d, p in sorted(_days(data_dir).items()) if d[5:] >= LATE}
    return {**read, **checked}


def gold_months(data_dir: Path) -> dict[str, str]:
    """"YYYY-MM" → the selling price at the month's end: read once from a public page for 2013–2024 (config/sjc-month-end.json), from the days since."""
    checked = {r["month"]: r["sell"] for r in json.loads((CONFIG_DIR / "sjc-month-end.json").read_text(encoding="utf-8"))["months"]}
    ends = {f"{y}-12": p["sell"] for y, p in gold_year_ends(data_dir).items()}
    return {**{d[:7]: p["sell"] for d, p in sorted(_days(data_dir).items()) if d[8:] >= "22"}, **checked, **ends}


def refresh_sjc_daily(data_dir: Path, *, get: Callable[[str], str | dict] = default_get, today: date) -> dict | str:
    path = Path(data_dir).joinpath(*FILE)
    saved = _read(path, {"days": {}})
    if saved.get("updated_on") == today.isoformat():
        return "fresh"
    dong = lambda millions: format((Decimal(str(millions)) * 1_000_000).quantize(Decimal(1)), "f")  # noqa: E731
    try:
        answer = get(URL)
        rows = (json.loads(answer) if isinstance(answer, str) else answer)["Data"]["goldPriceWorldHistories"]
        prices = sorted((datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00")).astimezone(VN), r["sellPrice"], r["buyPrice"]) for r in rows
                        if r["name"] == "SJC" and r["sellPrice"] and r["buyPrice"])
        if not prices:
            raise ValueError("empty")
        read = {at.date().isoformat(): {"sell": dong(sell), "buy": dong(buy)} for at, sell, buy in prices}  # the last price of each day
    except Exception:
        return {"status": "error"}
    _write(path, {"source": URL, "updated_on": today.isoformat(), "days": dict(sorted({**saved["days"], **read}.items()))})
    return {"status": "ok", "days": len(read)}
