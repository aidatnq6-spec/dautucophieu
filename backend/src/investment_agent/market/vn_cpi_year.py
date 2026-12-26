"""CPI bình quân năm của Việt Nam (spec 2026-12-26): the World Bank's yearly consumer price inflation (FP.CPI.TOTL.ZG), read once a day
into data/macro/vn-cpi-year.json as the source gives it; a blank year is left out, never filled."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Callable

from investment_agent.market.vn_gdp import _read, _write, default_get, parse_world_bank

FILE = ("macro", "vn-cpi-year.json")
URL = "https://api.worldbank.org/v2/country/VNM/indicator/FP.CPI.TOTL.ZG?format=json&per_page=100"
SOURCE = "https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=VN"


def cpi_years(data_dir: Path) -> list[dict]:
    return _read(Path(data_dir).joinpath(*FILE), {}).get("years") or []


def refresh_vn_cpi_year(data_dir: Path, *, get: Callable[[str], str] = default_get, today: date) -> dict | str:
    path = Path(data_dir).joinpath(*FILE)
    saved = _read(path, {"years": []})
    if saved.get("updated_on") == today.isoformat():
        return "today"
    try:
        updated, years = parse_world_bank(get(URL))
        if not years:
            raise ValueError("empty")
    except Exception:
        _write(path, {**saved, "updated_on": today.isoformat(), "errors": ["world_bank"]})
        return {"status": "error", "years": len(saved.get("years", []))}
    _write(path, {"updated_on": today.isoformat(), "lastupdated": updated, "source": SOURCE, "years": years, "errors": []})
    return {"status": "ok", "years": len(years)}
