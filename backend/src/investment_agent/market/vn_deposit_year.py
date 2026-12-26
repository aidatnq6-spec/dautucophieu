"""Lãi tiền gửi 12 tháng từng năm của Việt Nam (owner, 26/12/2026): the Asian Development Bank's Key Indicators series "Interest rates, On deposits,
Time: 12 months", supplied by the State Bank of Vietnam (whose own site refuses automated reading), read once a day into
data/macro/vn-deposit-year.json as given. Year-end figures; the source itself estimated 2000–2010. A blank year is left out, never filled. It
replaced the World Bank's FR.INR.DPST, which is deposits in general and stops at 2023: the two are never joined."""

from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Callable

from investment_agent.market.vn_gdp import _read, _write, default_get

FILE = ("macro", "vn-deposit-year.json")
INDICATOR, ECONOMY = "FMIR_OD_T12_XPA_PS", "VIE"
URL = f"https://kidb.adb.org/api/v5/sdmx/data/ADB,DF_MF/A.{INDICATOR}.{ECONOMY}?startPeriod=2000&format=sdmx-csv"
SOURCE = "https://kidb.adb.org/economies/viet-nam"


def _saved(path: Path) -> dict:
    saved = _read(path, {})
    return saved if saved.get("source") == SOURCE else {"source": SOURCE, "years": []}


def deposit_years(data_dir: Path) -> list[dict]:
    return _saved(Path(data_dir).joinpath(*FILE))["years"]


def parse_adb(text: str) -> list[dict]:
    rows = [r for r in csv.DictReader(io.StringIO(text.lstrip("\ufeff"))) if r.get("INDICATOR") == INDICATOR and r.get("ECONOMY_CODE") == ECONOMY and r.get("OBS_VALUE")]
    return sorted(({"year": int(r["TIME_PERIOD"]), "value": format(Decimal(r["OBS_VALUE"]), "f")} for r in rows), key=lambda y: y["year"])


def refresh_vn_deposit_year(data_dir: Path, *, get: Callable[[str], str] = default_get, today: date) -> dict | str:
    path = Path(data_dir).joinpath(*FILE)
    saved = _saved(path)
    if saved.get("updated_on") == today.isoformat():
        return "today"
    try:
        years = parse_adb(get(URL))
        if not years:
            raise ValueError("empty")
    except Exception:
        _write(path, {**saved, "updated_on": today.isoformat(), "errors": ["adb"]})
        return {"status": "error", "years": len(saved["years"])}
    _write(path, {"updated_on": today.isoformat(), "source": SOURCE, "years": years, "errors": []})
    return {"status": "ok", "years": len(years)}
