"""Every HOSE ticker's stored closes beside VN-Index, as the figures of the whole floor read them (Độ rộng thị trường, Mã đã rơi sâu). Public data only."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from .hose_joined import read_joined, since_joined
from .price_history import PriceHistoryStore, read_to
from .series import SeriesStore

READ_WITHIN = timedelta(days=14)  # a ticker not read for longer is left out rather than holding everyone's end date back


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
