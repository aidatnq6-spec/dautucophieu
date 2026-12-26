"""Lãi tiền gửi bình quân năm của Việt Nam (owner, 26/12/2026): the World Bank's yearly deposit rate (FR.INR.DPST, from the IMF; banks' rate on deposits in general, not the 12-month one), read once a day
into data/macro/vn-deposit-year.json as the source gives it; a blank year (2024 on, in 12/2026) is left out, never filled."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Callable

from investment_agent.market.vn_gdp import _read, _write, default_get, parse_world_bank

FILE = ("macro", "vn-deposit-year.json")
URL = "https://api.worldbank.org/v2/country/VNM/indicator/FR.INR.DPST?format=json&per_page=100"
SOURCE = "https://data.worldbank.org/indicator/FR.INR.DPST?locations=VN"


def deposit_years(data_dir: Path) -> list[dict]:
    return _read(Path(data_dir).joinpath(*FILE), {}).get("years") or []


def refresh_vn_deposit_year(data_dir: Path, *, get: Callable[[str], str] = default_get, today: date) -> dict | str:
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
