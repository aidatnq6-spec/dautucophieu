"""Độ rộng thị trường: reads every ticker's stored closes for domain.market_breadth, up to the newest session every ticker has been
read for (as VN-Index khi bỏ nhóm Vingroup). In memory for an hour. Public data only."""

from __future__ import annotations

import time
from datetime import date
from pathlib import Path

from investment_agent.domain.market_breadth import market_breadth
from investment_agent.domain.market_falls import market_falls
from investment_agent.domain.order_share import order_share
from investment_agent.market.floor_closes import read_floor
from investment_agent.market.hose_joined import crosses, scope_change
from investment_agent.market.sector_closes import read_sectors
from investment_agent.market.watchlist import load_groups

from .index_without import TTL_SECONDS

BANKS = "Ngân hàng"
_CACHE: dict = {}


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
