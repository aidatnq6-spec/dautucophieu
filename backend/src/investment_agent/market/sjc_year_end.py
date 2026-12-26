"""Giá bán ra vàng miếng SJC cuối mỗi năm (owner, 26/12/2026): 2009–2025 checked by hand between two public sources and kept in config/sjc-year-end.json with each
page's address; a later year is read once in January from CafeF's public history (robots.txt allows all; about two years kept there) into
data/macro/sjc-year-end.json. No price in the last ten days of December means no figure."""

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

from investment_agent.domain.pinned import CONFIG_DIR
from investment_agent.market.vn_gdp import _read, _write, default_get

URL = "https://cafef.vn/du-lieu/Ajax/ajaxgoldpricehistory.ashx?index=all"
FILE = ("macro", "sjc-year-end.json")
VN = ZoneInfo("Asia/Ho_Chi_Minh")
LATE = 22  # December


def gold_year_ends(data_dir: Path) -> dict[int, str]:
    """Year → đồng a lượng."""
    rows = json.loads((CONFIG_DIR / "sjc-year-end.json").read_text(encoding="utf-8"))["years"] + _read(Path(data_dir).joinpath(*FILE), {"years": []})["years"]
    return {r["year"]: r["sell"] for r in rows}


def refresh_sjc_year_end(data_dir: Path, *, get: Callable[[str], str | dict] = default_get, today: date) -> dict | str:
    year = today.year - 1
    if year in gold_year_ends(data_dir):
        return "fresh"
    try:
        answer = get(URL)
        rows = (json.loads(answer) if isinstance(answer, str) else answer)["Data"]["goldPriceWorldHistories"]
        prices = [(datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00")).astimezone(VN), r["sellPrice"]) for r in rows if r["name"] == "SJC" and r["sellPrice"]]
        at, sell = max(p for p in prices if p[0].year == year and p[0].month == 12 and p[0].day >= LATE)  # ValueError when there is none
    except Exception:
        return {"status": "error", "year": year}
    path = Path(data_dir).joinpath(*FILE)
    kept = _read(path, {"years": []})["years"]
    row = {"year": year, "date": at.date().isoformat(), "sell": format((Decimal(str(sell)) * 1_000_000).quantize(Decimal(1)), "f"), "source": URL}
    _write(path, {"updated_on": today.isoformat(), "years": [*kept, row]})
    return {"status": "ok", "year": year}
