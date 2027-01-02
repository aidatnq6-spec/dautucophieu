"""Every HOSE ticker's stored adjusted closes with its ICB level-2 sector (MAI buổi 5, 20/12/2026), never the watched list."""

from __future__ import annotations

import json
from pathlib import Path
from threading import Lock
from typing import Callable

from investment_agent.domain.investment_clock import year_returns

from .data_stamp import data_stamp, file_stamp
from .hose_joined import read_joined, since_joined
from .price_history import PriceHistoryStore


def read_sectors(data_dir: Path) -> dict[str, str]:
    """ticker -> ICB level-2 sector name, as the stored HOSE listing has it."""
    path = Path(data_dir) / "hose-listing.json"
    listing = (json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}).get("listing") or {}
    names = listing.get("icb_names") or {}
    return {s: names.get(c, c) for s, c in (listing.get("icb_codes") or {}).items()}


def read_sector_closes(data_dir: Path) -> tuple[dict[str, list[list[str]]], dict[str, str]]:
    """(ticker -> [[ISO day, close]] oldest first, ticker -> sector name); a file that does not read is a ticker without
    prices. A ticker that came from HNX on 28/12/2026 or later has its closes from that day on."""
    sectors = read_sectors(data_dir)
    store, closes = PriceHistoryStore(data_dir), {}
    joined = read_joined(data_dir)
    for s in sectors:
        try:
            rows = since_joined((store.read(s) or {}).get("closes") or [], joined.get(s))
        except (OSError, ValueError):
            continue
        if rows:
            closes[s] = rows
    return closes, sectors


_KEPT: dict[tuple[str, str], tuple[tuple, object]] = {}  # (data folder, what) -> (the files' versions, the result)
_LOCK = Lock()


def from_sector_closes(data_dir: Path, what: str, work: Callable[[dict, dict], object], *, also: tuple = ()):
    """work(closes, sectors), kept until a price file or the listing changes: reading 712 files takes a second (owner, 02/01/2027). Only the small
    result is kept, never the closes, which would hold some hundred megabytes; callers must not change it. also: versions of other inputs."""
    data_dir = Path(data_dir)
    with _LOCK:
        stamp = (data_stamp(data_dir / "price-history"), file_stamp(data_dir / "hose-listing.json"), *also)
        kept = _KEPT.get((str(data_dir.resolve()), what))
        if kept is None or kept[0] != stamp:
            kept = (stamp, work(*read_sector_closes(data_dir)))
            _KEPT[(str(data_dir.resolve()), what)] = kept
    return kept[1]


def sector_year_returns(data_dir: Path) -> tuple[dict[str, dict[int, float]], dict[str, str]]:
    """(ticker -> change of each calendar year, ticker -> sector name) of every HOSE ticker, for Đồng hồ đầu tư and Cổ phiếu theo pha."""
    return from_sector_closes(data_dir, "year_returns", lambda closes, sectors: ({s: year_returns(c) for s, c in closes.items()}, sectors))
