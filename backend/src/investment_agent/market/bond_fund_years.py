"""Giá chứng chỉ quỹ trái phiếu cuối mỗi năm (owner, 26/12/2026): Fmarket's public price history of every bond fund it lists, the lesson's "chứng chỉ quỹ trái
phiếu" as they really did, read about once a month into data/fund-year-ends.json. The requests name every fund, never the owner's. Funds already closed are not
listed there, so the past leans to those that lasted; one that leaves the list later keeps what was saved. The days since 1 January of last year are kept too, for
a year the owner's ledger only partly covers; between two reads fund_nav's daily list carries them on."""

import time
from datetime import date
from pathlib import Path
from typing import Callable

from investment_agent.market.fund_nav import BODY, HISTORY_FILE, URL as LIST_URL
from investment_agent.market.vn_gdp import _read, _write

HISTORY_URL = "https://api.fmarket.vn/res/product/get-nav-history"
FILE = "fund-year-ends.json"
REFRESH_DAYS, LATE = 30, "12-22"


def bond_fund_years(data_dir: Path) -> dict[str, dict]:
    """{code: {year: {date, nav}}}, the last price of each year's last ten days."""
    return _read(Path(data_dir) / FILE, {"funds": {}})["funds"]


def bond_fund_days(data_dir: Path) -> dict[str, dict[str, str]]:
    """{code: {day: nav}} of the bond funds alone."""
    listed = _read(Path(data_dir) / HISTORY_FILE, {})
    return {code: dict(sorted({**days, **listed.get(code, {})}.items())) for code, days in _read(Path(data_dir) / FILE, {}).get("days", {}).items()}


def bond_fund_months(data_dir: Path) -> dict[str, dict[str, str]]:
    """{code: {"YYYY-MM": nav}}, the last price of each month's last days."""
    return _read(Path(data_dir) / FILE, {}).get("months", {})


def _month_ends(rows: list[dict]) -> dict[str, str]:
    late = sorted((r["navDate"][:10], r["nav"]) for r in rows if r.get("nav") and r["navDate"][8:10] >= "22")
    return {d[:7]: str(nav) for d, nav in late}


def _year_ends(rows: list[dict]) -> dict[str, dict]:
    late = sorted((r["navDate"][:10], r["nav"]) for r in rows if r.get("nav") and r["navDate"][5:10] >= LATE)
    return {d[:4]: {"date": d, "nav": str(nav)} for d, nav in late}


def refresh_bond_fund_years(data_dir: Path, *, post: Callable[[str, dict], dict], today: date, sleep=time.sleep) -> dict | str:
    path = Path(data_dir) / FILE
    saved = _read(path, {"funds": {}})
    done, tried = saved.get("updated_on"), saved.get("tried_on")
    if tried == today.isoformat() or (done and "months" in saved and (today - date.fromisoformat(done)).days < REFRESH_DAYS):
        return "fresh"
    try:
        listed = post(LIST_URL, {**BODY, "fundAssetTypes": ["BOND"]})["data"]["rows"]
        if not listed:
            raise ValueError("empty")
        read, days, months = {}, dict(saved.get("days", {})), dict(saved.get("months", {}))
        for fund in listed:
            sleep(0.5)
            answer = post(HISTORY_URL, {"isAllData": 1, "productId": fund["id"], "fromDate": None, "toDate": f"{today:%Y%m%d}"})
            recent = {r["navDate"][:10]: str(r["nav"]) for r in answer.get("data") or [] if r.get("nav") and int(r["navDate"][:4]) >= today.year - 1}
            if recent:
                days[fund["shortName"]] = dict(sorted({**days.get(fund["shortName"], {}), **recent}.items()))
            if ended := {m: v for m, v in _month_ends(answer.get("data") or []).items() if m < today.isoformat()[:7]}:
                months[fund["shortName"]] = dict(sorted({**months.get(fund["shortName"], {}), **ended}.items()))
            ends = {y: e for y, e in _year_ends(answer.get("data") or []).items() if int(y) < today.year}
            if ends:
                read[fund["shortName"]] = ends
    except Exception:
        _write(path, {**saved, "tried_on": today.isoformat()})
        return {"status": "error", "funds": len(saved["funds"])}
    _write(path, {"source": "Fmarket", "url": HISTORY_URL, "updated_on": today.isoformat(), "funds": {**saved["funds"], **read}, "days": days, "months": months})
    return {"status": "ok", "funds": len(listed)}
