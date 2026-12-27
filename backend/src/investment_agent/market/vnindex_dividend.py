"""Tỷ suất cổ tức của VN-Index cuối mỗi năm (owner, 26/12/2026), so that the stocks of Mức lời khi để yên count their dividends: 2014–2025 kept in
config/vnindex-dividend-yield.json with where each figure comes from; a later year is read in January, until the figure of 31/12 is there or 10/1 has passed, from VNDirect's public ratios (cash dividends of the
last four quarters ÷ market capitalisation) into data/macro/vnindex-dividend-yield.json. None at the year end means no figure."""

import json
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Callable

from investment_agent.domain.pinned import CONFIG_DIR
from investment_agent.market.vn_gdp import _read, _write, default_get

URL = "https://api-finfo.vndirect.com.vn/v4/ratios?q=code:VNINDEX~ratioCode:DIVIDEND_YIELD~reportDate:gte:{year}-12-22~reportDate:lte:{year}-12-31&size=50"
NAME = "vnindex-dividend-yield.json"


def dividend_years(data_dir: Path) -> dict[int, str]:
    """Year → percent."""
    rows = json.loads((CONFIG_DIR / NAME).read_text(encoding="utf-8"))["years"] + _read(Path(data_dir) / "macro" / NAME, {"years": []})["years"]
    return {r["year"]: r["percent"] for r in rows}


def refresh_dividend_years(data_dir: Path, *, get: Callable[[str], str | dict] = default_get, today: date) -> dict | str:
    year = today.year - 1
    path = Path(data_dir) / "macro" / NAME
    kept = _read(path, {"years": []})["years"]
    early = any(r["year"] == year and r["date"] < f"{year}-12-31" for r in kept) and today <= date(today.year, 1, 10)
    if year in dividend_years(data_dir) and not early:
        return "fresh"
    try:
        answer = get(URL.format(year=year))
        rows = [r for r in (json.loads(answer) if isinstance(answer, str) else answer)["data"] if r["code"] == "VNINDEX" and r["ratioCode"] == "DIVIDEND_YIELD"
                and f"{year}-12-22" <= r["reportDate"] <= f"{year}-12-31"]
        last = max(rows, key=lambda r: r["reportDate"])
        percent = (Decimal(str(last["value"])) * 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
        if not 0 < percent < 20:
            raise ValueError("yield")
    except Exception:
        return {"status": "error", "year": year}
    kept = [r for r in kept if r["year"] != year]
    _write(path, {"updated_on": today.isoformat(), "years": [*kept, {"year": year, "date": last["reportDate"], "percent": str(percent), "source": URL.format(year=year)}]})
    return {"status": "ok", "year": year}
