"""Giá các quỹ đại diện của sáu chiến lược (My Portfolio buổi 3): Fmarket's public price history of the three funds the lesson names that it lists, read about once
a month into data/strategy-funds.json; between two reads fund_nav's daily list carries them on. The three are fixed, so a request tells nothing of the owner."""

import time
from datetime import date
from pathlib import Path
from typing import Callable

from investment_agent.market.bond_fund_years import HISTORY_URL
from investment_agent.market.fund_nav import BODY, HISTORY_FILE, URL as LIST_URL
from investment_agent.market.vn_gdp import _read, _write

FUNDS = ("DCDS", "VESAF", "VIBF")
FILE = "strategy-funds.json"
REFRESH_DAYS = 30


def strategy_fund_days(data_dir: Path) -> dict[str, dict[str, str]]:
    """{code: {day: nav}}, oldest first; a fund never read is left out."""
    saved, listed = _read(Path(data_dir) / FILE, {}).get("funds", {}), _read(Path(data_dir) / HISTORY_FILE, {})
    return {code: dict(sorted({**saved[code], **listed.get(code, {})}.items())) for code in FUNDS if code in saved}


def refresh_strategy_funds(data_dir: Path, *, post: Callable[[str, dict], dict], today: date, sleep=time.sleep) -> dict | str:
    path = Path(data_dir) / FILE
    saved = _read(path, {"funds": {}})
    done = saved.get("updated_on")
    if saved.get("tried_on") == today.isoformat() or (done and (today - date.fromisoformat(done)).days < REFRESH_DAYS):
        return "fresh"
    try:
        ids = {f["shortName"]: f["id"] for f in post(LIST_URL, BODY)["data"]["rows"]}
        read = {}
        for code in FUNDS:
            if code not in ids:
                continue
            sleep(0.5)
            answer = post(HISTORY_URL, {"isAllData": 1, "productId": ids[code], "fromDate": None, "toDate": f"{today:%Y%m%d}"})
            if days := {r["navDate"][:10]: str(r["nav"]) for r in answer.get("data") or [] if r.get("nav")}:
                read[code] = {**saved["funds"].get(code, {}), **days}
        if not read:
            raise ValueError("empty")
    except Exception:
        _write(path, {**saved, "tried_on": today.isoformat()})
        return {"status": "error", "funds": len(saved["funds"])}
    _write(path, {"source": "Fmarket", "url": HISTORY_URL, "updated_on": today.isoformat(), "funds": {**saved["funds"], **read}})
    return {"status": "ok", "funds": len(read)}
