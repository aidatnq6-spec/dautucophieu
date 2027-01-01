"""Độ rộng thị trường: reads every ticker's stored closes for domain.market_breadth, up to the newest session every ticker has been
read for (as VN-Index khi bỏ nhóm Vingroup). In memory for an hour. Public data only."""

from __future__ import annotations

import time
from datetime import date
from pathlib import Path

from investment_agent.domain.market_breadth import market_breadth
from investment_agent.domain.market_falls import market_falls
from investment_agent.domain.order_share import order_share
from investment_agent.market.hose_joined import crosses, read_joined, scope_change, since_joined
from investment_agent.market.price_history import PriceHistoryStore, read_to
from investment_agent.market.sector_closes import read_sectors
from investment_agent.market.series import SeriesStore
from investment_agent.market.watchlist import load_groups

from .index_without import READ_WITHIN, TTL_SECONDS

BANKS = "Ngân hàng"
_CACHE: dict = {}


def read_floor(data_dir: Path, *, today: date) -> dict:
    """The whole floor's stored closes: {reason, index, closes, not_read}, each ticker from the day it joined HOSE, up to the newest session all were read for."""
    store = PriceHistoryStore(data_dir)
    joined = read_joined(data_dir)  # a ticker counts from the day it joined HOSE (spec 2027-01-01)
    read = {p.stem: {**r, "closes": rows} for p in sorted(store.root.glob("*.json"))
            if (r := store.read(p.stem)) and r.get("fetched_at") and (rows := since_joined(r.get("closes") or [], joined.get(p.stem)))}
    fresh = {s: r for s, r in read.items() if read_to(r) >= today - READ_WITHIN}
    if not fresh:
        return {"reason": "no_prices"}
    until = min(read_to(r) for r in fresh.values()).isoformat()
    # no session before the first stored close can be counted
    floor = min(r["closes"][0][0] for r in fresh.values())
    index = [(d, v) for t, v in SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d") if floor <= (d := t.date().isoformat()) <= until]
    return {"reason": None, "index": index, "closes": {s: {d: float(c) for d, c in r["closes"]} for s, r in fresh.items()}, "until": until, "not_read": len(read) - len(fresh)}


def breadth_board(data_dir: Path, *, today: date) -> dict:
    data_dir = Path(data_dir)
    key = (str(data_dir), today)
    hit = _CACHE.get(key)
    if hit and time.monotonic() - hit[0] < TTL_SECONDS:
        return hit[1]
    board = read_floor(data_dir, today=today)
    if board["reason"]:
        return {"reason": board["reason"]}
    index, closes, until = board["index"], board["closes"], board["until"]
    vn30, vn30_as_of = load_groups(data_dir, "VN30")
    vn100, vn100_as_of = load_groups(data_dir, "VN100")
    out = market_breadth(index, closes,
                         banks={s for s, name in read_sectors(data_dir).items() if name == BANKS}, vn30=vn30)
    if out is None:
        return {"reason": "no_index"}
    out |= {"reason": None, "tickers": len(closes), "not_read": board["not_read"], "vn30_as_of": vn30_as_of, "vn100_as_of": vn100_as_of,
            "joined": scope_change(data_dir) if crosses(out["line"][0]["date"], until) else None,
            "falls": market_falls(index, closes),
            "orders": order_share(index, {s: closes[s] for s in vn100 if s in closes})}
    _CACHE.clear()
    _CACHE[key] = (time.monotonic(), out)
    return out
