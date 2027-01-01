"""HOSE sau khi nhận mã từ HNX (spec 2027-01-01): 299 tickers moved from HNX to HOSE on 28/12/2026. The price stores keep a ticker's whole series whatever
its exchange, so every figure of the whole floor reads a ticker from the day it joined HOSE. Tickers that came before that day stay as they were counted."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

MOVED = "2026-12-28"


def read_joined(data_dir: Path) -> dict[str, str]:
    """ticker -> ISO day it joined HOSE, for those that joined on MOVED or later; empty when no listing with the days is kept."""
    try:
        listing = json.loads((Path(data_dir) / "hose-listing.json").read_text(encoding="utf-8"))["listing"]
        return dict(listing.get("joined") or {})
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def since_joined(rows: list, day: str | None) -> list:
    """The [ISO day, close] rows from the day the ticker joined; all of them for one that was there before."""
    return rows if day is None else [r for r in rows if r[0] >= day]


def crosses(first: date | str, last: date | str) -> bool:
    """Whether a comparison between these two days has sessions on both sides of the move."""
    return str(first) < MOVED <= str(last)


def scope_change(data_dir: Path) -> dict | None:
    """The move itself: its day and how many tickers came on it."""
    n = sum(d == MOVED for d in read_joined(data_dir).values())
    return {"date": MOVED, "tickers": n} if n else None
