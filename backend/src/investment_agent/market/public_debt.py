"""Nợ công (spec 2026-12-20). The official yearly figures are typed by hand into config/public-debt.json with their sources: no public source gives
them to a program (checked 20/12/2026: the IMF answers 403, DBnomics refuses robots). The World Bank's API gives the external debt of the
public sector (public and publicly guaranteed, long term) and nominal GDP, read once a day into data/macro/vn-public-debt.json."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Callable

from investment_agent.domain.pinned import CONFIG_DIR
from investment_agent.market.vn_gdp import _read, _write, default_get, parse_world_bank

FILE = ("macro", "vn-public-debt.json")
DEBT_URL, GDP_URL = (f"https://api.worldbank.org/v2/country/VNM/indicator/{code}?format=json&per_page=100" for code in ("DT.DOD.DPPG.CD", "NY.GDP.MKTP.CD"))
SOURCE = "https://data.worldbank.org/indicator/DT.DOD.DPPG.CD?locations=VN"


def load_public_debt() -> dict:
    return json.loads((CONFIG_DIR / "public-debt.json").read_text(encoding="utf-8"))


def read_external(data_dir: Path) -> dict:
    return _read(Path(data_dir).joinpath(*FILE), {"years": []})


def refresh_external(data_dir: Path, *, get: Callable[[str], str] = default_get, today: date) -> dict:
    """Once a day; a failed read keeps the years stored and is tried again on the next run."""
    path, saved = Path(data_dir).joinpath(*FILE), read_external(data_dir)
    if saved.get("updated_on") == today.isoformat() and not saved.get("errors"):
        return {"status": "today", "years": len(saved["years"])}
    try:
        updated, debts = parse_world_bank(get(DEBT_URL))
        gdp = {y["year"]: y["value"] for y in parse_world_bank(get(GDP_URL))[1]}
        if not debts:
            raise ValueError("empty")
    except Exception:  # noqa: BLE001 - whatever the failure, the stored years stay and the page says so
        _write(path, {**saved, "updated_on": today.isoformat(), "errors": ["world_bank"]})
        return {"status": "error", "years": len(saved["years"])}
    years = [{"year": y["year"], "debt": y["value"], "gdp": gdp.get(y["year"])} for y in debts]
    _write(path, {"updated_on": today.isoformat(), "lastupdated": updated, "source": SOURCE, "years": years, "errors": []})
    return {"status": "ok", "years": len(years)}
