"""Giá chứng chỉ quỹ trái phiếu cuối mỗi năm (owner, 26/12/2026): Fmarket's public price history of every bond fund it lists, the lesson's "chứng chỉ quỹ trái
phiếu" as they really did, read about once a month into data/fund-year-ends.json. The requests name every fund, never the owner's. Funds already closed are not
listed there, so the past leans to those that lasted; one that leaves the list later keeps what was saved."""

import time
from datetime import date
from pathlib import Path
from typing import Callable

from investment_agent.market.fund_nav import BODY, URL as LIST_URL
from investment_agent.market.vn_gdp import _read, _write

HISTORY_URL = "https://api.fmarket.vn/res/product/get-nav-history"
FILE = "fund-year-ends.json"
REFRESH_DAYS, LATE = 30, "12-22"


def bond_fund_years(data_dir: Path) -> dict[str, dict]:
    """{code: {year: {date, nav}}}, the last price of each year's last ten days."""
    return _read(Path(data_dir) / FILE, {"funds": {}})["funds"]


def _year_ends(rows: list[dict]) -> dict[str, dict]:
    late = sorted((r["navDate"][:10], r["nav"]) for r in rows if r.get("nav") and r["navDate"][5:10] >= LATE)
    return {d[:4]: {"date": d, "nav": str(nav)} for d, nav in late}


def refresh_bond_fund_years(data_dir: Path, *, post: Callable[[str, dict], dict], today: date, sleep=time.sleep) -> dict | str:
    path = Path(data_dir) / FILE
    saved = _read(path, {"funds": {}})
    done, tried = saved.get("updated_on"), saved.get("tried_on")
    if tried == today.isoformat() or (done and (today - date.fromisoformat(done)).days < REFRESH_DAYS):
        return "fresh"
    try:
        listed = post(LIST_URL, {**BODY, "fundAssetTypes": ["BOND"]})["data"]["rows"]
        if not listed:
            raise ValueError("empty")
        read = {}
        for fund in listed:
            sleep(0.5)
            answer = post(HISTORY_URL, {"isAllData": 1, "productId": fund["id"], "fromDate": None, "toDate": f"{today:%Y%m%d}"})
            ends = {y: e for y, e in _year_ends(answer.get("data") or []).items() if int(y) < today.year}
            if ends:
                read[fund["shortName"]] = ends
    except Exception:
        _write(path, {**saved, "tried_on": today.isoformat()})
        return {"status": "error", "funds": len(saved["funds"])}
    _write(path, {"source": "Fmarket", "url": HISTORY_URL, "updated_on": today.isoformat(), "funds": {**saved["funds"], **read}})
    return {"status": "ok", "funds": len(listed)}
