"""Every HOSE ticker's stored adjusted closes with its ICB level-2 sector (MAI buổi 5, 20/12/2026), never the watched list."""

from __future__ import annotations

import json
from pathlib import Path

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
