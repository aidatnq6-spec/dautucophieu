"""Đọc biểu đồ cuối tuần của danh sách theo dõi và VN-Index (Elliott, Bài 24), from the long store. Read only; nothing is filled in."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from investment_agent.domain.week_changes import week_changes

from .price_history import PriceHistoryStore
from .series import SeriesStore


def _told(symbol: str, rows: list[tuple[date, float]], now: datetime) -> dict | None:
    got = week_changes(rows, now)
    return got and {"symbol": symbol, **got, "change": round(got["change"], 4)}


def week_board(data_dir: Path, symbols: list[str], now: datetime) -> dict:
    """rows: the tickers something changed for in the newest finished week, the largest move first; index: always told; missing: no price of that week."""
    store = PriceHistoryStore(Path(data_dir))
    read = {s: _told(s, [(date.fromisoformat(d), float(c)) for d, c in (store.read(s) or {}).get("closes") or [] if float(c) > 0], now) for s in symbols}
    index = _told("VNINDEX", [(t.date(), float(v)) for t, v in SeriesStore(Path(data_dir) / "trend-sources").read("VNINDEX-1d")], now)
    week = max((r["week"] for r in [*read.values(), index] if r), default=None)
    current = [r for r in read.values() if r and r["week"] == week]
    return {"week": week, "index": index if index and index["week"] == week else None, "checked": len(current),
            "missing": [s for s, r in read.items() if not r or r["week"] != week],
            "rows": sorted((r for r in current if r["changed"]), key=lambda r: (-abs(r["change"]), r["symbol"]))}
