"""Mã đã rơi sâu thì sau đó ra sao: domain.deep_stocks over the whole floor's stored closes, in memory for an hour. Public data only."""

from __future__ import annotations

import time
from datetime import date
from pathlib import Path

from investment_agent.domain.deep_stocks import deep_stocks, ticker_fall
from investment_agent.market.floor_closes import read_floor

from .index_without import TTL_SECONDS

_CACHE: dict = {}


def _kept(data_dir: Path, today: date) -> tuple[dict, dict]:
    key = (str(data_dir), today)
    hit = _CACHE.get(key)
    if hit and time.monotonic() - hit[0] < TTL_SECONDS:
        return hit[1], hit[2]
    floor = read_floor(data_dir, today=today)
    if floor["reason"]:
        return {"reason": floor["reason"]}, floor
    out = deep_stocks(floor["index"], floor["closes"])
    board = {"reason": None, **out} if out else {"reason": "no_index"}
    _CACHE.clear()
    _CACHE[key] = (time.monotonic(), board, floor)
    return board, floor


def deep_stocks_board(data_dir: Path, *, today: date) -> dict:
    return _kept(Path(data_dir), today)[0]


def deep_ticker(data_dir: Path, symbol: str, *, today: date) -> dict:
    """The line on a ticker's page; {"reason": "short"} with under 200 sessions on HOSE within the year, or no price in the store."""
    board, floor = _kept(Path(data_dir), today)
    if board["reason"]:
        return {"reason": board["reason"]}
    out = ticker_fall(floor["index"], floor["closes"].get(symbol, {}), board["once"]["groups"])
    return {"reason": None, **out} if out else {"reason": "short"}
