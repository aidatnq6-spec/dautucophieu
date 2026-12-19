"""Đọc cổ đông và giao dịch nội bộ hằng đêm (owner, 15/12/2026): every watched ticker's major holders and officers (data/company, read
again after 30 days) and HOSE trade notices (data/insider, after a day), as the ticker page reads them, so that Sở hữu cô đặc quá cao,
Lãnh đạo nắm ít cổ phiếu and Bán ra quanh đợt ESOP cover the whole watchlist, not only the tickers opened lately. Counts only are reported.
"""

import time
from datetime import datetime
from pathlib import Path
from typing import Callable

from .company_people import PeopleStore, company_people
from .insider_deals import InsiderStore, insider_deals
from .leading import with_retries


def _tally(before: dict | None, view: dict, counts: dict) -> None:
    if view.get("reason") or view.get("stale"):
        counts["failed"] += 1
    elif before is not None and view.get("fetched_at") == before.get("fetched_at"):
        counts["kept"] += 1
    else:
        counts["refreshed"] += 1


def sync_holders(data_dir: Path, symbols: list[str], *, people_fetch: Callable[[str], dict], get: Callable[[str], str], now: datetime,
                 sleep: Callable[[float], None] = time.sleep, pace: float = 0.5) -> dict:
    people_fetch, get = with_retries(people_fetch, sleep), with_retries(get, sleep)
    people_store, insider_store = PeopleStore(data_dir), InsiderStore(data_dir)
    people = {"refreshed": 0, "kept": 0, "failed": 0}
    insider = {"refreshed": 0, "kept": 0, "failed": 0}
    for i, symbol in enumerate(symbols):
        if i:
            sleep(pace)
        before = people_store.read(symbol)
        _tally(before, company_people(people_store, symbol, fetch=people_fetch, now=now), people)
        before = insider_store.read(symbol)
        _tally(before, insider_deals(insider_store, symbol, get=get, now=now), insider)
    failed = people["failed"] + insider["failed"]
    return {"status": "partial" if failed else "ok", "symbols": len(symbols), "people": people, "insider": insider}
