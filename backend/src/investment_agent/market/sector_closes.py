"""Every HOSE ticker's stored adjusted closes with its ICB level-2 sector (MAI buổi 5, 20/12/2026), never the watched list."""

from __future__ import annotations

import json
from pathlib import Path

from .price_history import PriceHistoryStore


def read_sector_closes(data_dir: Path) -> tuple[dict[str, list[list[str]]], dict[str, str]]:
    """(ticker -> [[ISO day, close]] oldest first, ticker -> sector name); a file that does not read is a ticker without prices."""
    path = Path(data_dir) / "hose-listing.json"
    listing = (json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}).get("listing") or {}
    names = listing.get("icb_names") or {}
    sectors = {s: names.get(c, c) for s, c in (listing.get("icb_codes") or {}).items()}
    store, closes = PriceHistoryStore(data_dir), {}
    for s in sectors:
        try:
            rows = (store.read(s) or {}).get("closes") or []
        except (OSError, ValueError):
            continue
        if rows:
            closes[s] = rows
    return closes, sectors
