"""Giá dài hạn đã điều chỉnh: VNDirect's adjusted daily close (adClose, thousand đồng) since 2013 for every HOSE ticker.

VNDirect works the adjusted series out again after each bonus issue or stock dividend, so a ticker's whole series is fetched at once
and replaces what was stored. One public call per ticker (about 3,500 rows); every listed ticker is kept, not only watched ones.
A ticker never fetched comes first, then those not refreshed for a week, oldest first, up to the limit of the run. An empty answer
keeps what is stored; nothing is filled in.

Every night two more calls read the last three weeks of the whole floor (top_up, owner 26/12/2026): a ticker whose stored closes match
it day by day gets the new sessions added; one that differs had its series worked out again (a dividend, an issue) and is fetched whole
the same night, before the others. So every ticker is at the latest session, not within a week of it.
"""

import json
import os
import re
import time
from collections import Counter, defaultdict
from datetime import date, datetime, time as time_of_day, timedelta
from zoneinfo import ZoneInfo
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable

from .hose_joined import read_joined
from .leading import with_retries

URL = ("https://api-finfo.vndirect.com.vn/v4/stock_prices?sort=date&q=code:{symbol}~date:gte:" + "2013-01-01"
       + "&size=9999&fields=code,date,adClose")
# Some 440 codes a session: three weeks are about 6,600 rows, one page.
BOARD_URL = ("https://api-finfo.vndirect.com.vn/v4/stock_prices?sort=date&q=floor:HOSE~date:gte:{since}~date:lte:{until}&size=9999&fields=code,date,adClose")
BOARD_DAYS = timedelta(days=21)  # long enough to hold sessions from both sides of the Tết holiday
SOURCE = "vndirect:finfo"
# Days VN-Index traded since 2013, for the sessions a ticker's store lacks before the official calendar files begin (owner, 26/11/2026):
# not an official calendar, and a day the whole source lacks is missing here too.
INDEX_SESSIONS_URL = ("https://api-finfo.vndirect.com.vn/v4/vnmarket_prices?sort=date&q=code:VNINDEX~date:gte:2013-01-01&size=9999"
                      "&fields=code,date,close")
# The stalest tickers are refreshed every night, up to the limit (60 of about 410: each within about a week); only one fetched in the
# last 20 hours waits. A fixed 7-day age let a whole load come due on one night and lag two weeks (owner, 28/11/2026).
FRESH = timedelta(hours=20)
VN = ZoneInfo("Asia/Ho_Chi_Minh")
CLOSED_AT = time_of_day(15, 0)  # HOSE's closing auction ends 14:45; before 15:00 the day's figure is the price of the moment, not a close
_SYMBOL = re.compile(r"^[A-Z0-9]{1,10}$")


class PriceHistoryStore:
    def __init__(self, data_dir: Path):
        self.root = Path(data_dir) / "price-history"

    def _path(self, symbol: str) -> Path:
        if not _SYMBOL.fullmatch(symbol or ""):
            raise ValueError("invalid symbol")
        return self.root / f"{symbol}.json"

    def read(self, symbol: str) -> dict | None:
        path = self._path(symbol)
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def save(self, symbol: str, record: dict) -> None:
        path = self._path(symbol)
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)


def read_index_sessions(data_dir: Path) -> dict | None:
    path = Path(data_dir) / "index-sessions" / "VNINDEX.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def sync_index_sessions(data_dir: Path, *, get: Callable[[str], str], now: datetime) -> dict:
    rows = json.loads(get(INDEX_SESSIONS_URL)).get("data") or []
    dates = sorted({str(r["date"])[:10] for r in rows if r.get("code") == "VNINDEX" and r.get("close") is not None and r.get("date")})
    if not dates:
        return {"status": "empty", "sessions": 0}
    path = Path(data_dir) / "index-sessions" / "VNINDEX.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"source": SOURCE, "fetched_at": now.isoformat(), "dates": dates}), encoding="utf-8")
    os.replace(tmp, path)
    return {"status": "ok", "sessions": len(dates)}


def parse_closes(text: str, *, symbol: str) -> list[list[str]]:
    days: dict[str, str] = {}
    for r in json.loads(text).get("data") or []:
        try:
            if r.get("code") != symbol or r.get("adClose") is None:
                continue
            day, close = str(r["date"])[:10], Decimal(str(r["adClose"]))
        except (InvalidOperation, KeyError, TypeError):
            continue
        if close.is_finite() and close > 0:
            days[day] = format(close.normalize(), "f")
    return [[d, days[d]] for d in sorted(days)]


def read_to(record: dict) -> date:
    """The last day the ticker's closes were read for: by its own fetch, or by the floor's (topped_to)."""
    at = datetime.fromisoformat(record["fetched_at"]).astimezone(VN)
    own = at.date() if at.time() >= CLOSED_AT else at.date() - timedelta(days=1)
    return max(own, date.fromisoformat(record["topped_to"])) if record.get("topped_to") else own


def _board(texts: list[str], *, before: str | None) -> tuple[dict[str, dict[str, str]], str]:
    """{code: {day: close}} and the last session posted in full: a day with under nine tenths of the rows of the day before is still
    being posted and is left for the next run, as is `before` (today, while it trades) and anything later."""
    rows = []
    for text in texts:
        payload = json.loads(text)
        part = payload.get("data") or []
        if (payload.get("totalElements") or len(part)) > len(part):
            raise ValueError("incomplete_board")
        rows += part
    if not rows:
        raise ValueError("incomplete_board")
    by: dict[str, dict[str, str]] = defaultdict(dict)
    for r in rows:
        try:
            day, close = str(r["date"])[:10], Decimal(str(r["adClose"]))
        except (InvalidOperation, KeyError, TypeError):
            continue
        if close.is_finite() and close > 0 and (before is None or day < before):
            by[str(r.get("code"))][day] = format(close.normalize(), "f")
    count = Counter(d for days in by.values() for d in days)
    days = sorted(count)
    if len(days) > 1 and count[days[-1]] * 10 < count[days[-2]] * 9:
        days.pop()
    if not days:
        raise ValueError("incomplete_board")
    return {s: {d: c for d, c in v.items() if d <= days[-1]} for s, v in by.items()}, days[-1]


def top_up(store: PriceHistoryStore, listed: list[str], *, get: Callable[[str], str], now: datetime) -> dict:
    """Adds the floor's new sessions to the tickers whose stored closes match it; "reload": the ones to fetch whole."""
    local = now.astimezone(VN)
    start, half = local.date() - BOARD_DAYS, BOARD_DAYS // 2
    since = start.isoformat()
    # two halves: since the HNX tickers came, three weeks of the floor are more rows than one answer holds (01/01/2027)
    spans = ((start, start + half), (start + half + timedelta(days=1), local.date()))
    joined = read_joined(store.root.parent)
    board, last = _board([get(BOARD_URL.format(since=a.isoformat(), until=b.isoformat())) for a, b in spans], before=local.date().isoformat() if local.time() < CLOSED_AT else None)
    topped, reload = 0, []
    for s in listed:
        record = store.read(s)
        if not record or not record.get("closes") or not record.get("fetched_at"):
            continue  # never fetched: first in the night's turn already
        upto = read_to(record).isoformat()
        have = {d: c for d, c in record["closes"] if d >= max(since, joined.get(s, since))}  # the floor has no day a ticker was still on HNX
        theirs = board.get(s, {})
        new = {d: c for d, c in theirs.items() if d > upto and d not in have}
        same = upto >= since and {d: c for d, c in have.items() if d <= last} == {d: c for d, c in theirs.items() if d not in new}
        if not same or (new and not have):  # nothing to compare the new sessions with
            reload.append(s)
            continue
        store.save(s, {**record, "closes": record["closes"] + [[d, new[d]] for d in sorted(new)], "topped_at": now.isoformat(), "topped_to": max(last, upto)})
        topped += 1
    return {"to": last, "topped": topped, "reload": reload}


def _due(store: PriceHistoryStore, symbols: list[str], now: datetime) -> list[str]:
    ages = []
    for s in symbols:
        record = store.read(s)
        when = datetime.fromisoformat(record["fetched_at"]) if record and record.get("fetched_at") else None
        if when is None or now - when >= FRESH:
            ages.append((when is not None, when.isoformat() if when else "", s))
    return [s for _, _, s in sorted(ages)]


def sync_price_history(data_dir: Path, *, get: Callable[[str], str], now: datetime, symbols: list[str] | None = None, limit: int = 60,
                       sleep: Callable[[float], None] = time.sleep, pace: float = 0.5) -> dict:
    store, board = PriceHistoryStore(data_dir), None
    get = with_retries(get, sleep)
    if symbols:
        todo = [s.strip().upper() for s in symbols if _SYMBOL.fullmatch(s.strip().upper())]
        due = len(todo)
    else:
        listing = json.loads((Path(data_dir) / "hose-listing.json").read_text(encoding="utf-8")) if (Path(data_dir) / "hose-listing.json").is_file() else {}
        listed = [s for s in (listing.get("listing") or {}).get("symbols") or [] if _SYMBOL.fullmatch(str(s))]
        pending = _due(store, listed, now)
        try:
            board = top_up(store, listed, get=get, now=now)
        except Exception as exc:  # noqa: BLE001 - reported; the night's turn still runs
            board = {"error": type(exc).__name__, "reload": []}
        first = set(board["reload"])
        due, todo = len(pending), (board["reload"] + [s for s in pending if s not in first])[:max(0, limit)]
    updated = empty = 0
    failed: dict[str, str] = {}
    for i, symbol in enumerate(todo):
        if i:
            sleep(pace)
        try:
            closes = parse_closes(get(URL.format(symbol=symbol)), symbol=symbol)
            local = now.astimezone(VN)
            if local.time() < CLOSED_AT:  # a run during the session keeps no price of the day still trading (owner, 26/11/2026)
                closes = [c for c in closes if c[0] != local.date().isoformat()]
        except Exception as exc:  # noqa: BLE001 - one ticker failing must not stop the run; it is reported
            failed[symbol] = type(exc).__name__
            continue
        if not closes:
            empty += 1
            continue
        store.save(symbol, {"symbol": symbol, "fetched_at": now.isoformat(), "source": SOURCE, "adjusted": True, "unit": "nghìn đồng",
                            "closes": closes})
        updated += 1
    out = {"status": "partial" if failed or (board and "error" in board) else "ok", "due": due, "updated": updated, "empty": empty, "failed": failed}
    return out if board is None else {**out, "board": {**board, "reload": len(board["reload"])}}
