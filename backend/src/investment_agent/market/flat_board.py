"""Mã đang đi ngang của danh sách theo dõi (DHE Bài 09, spec 2026-12-27-di-ngang-design.md), from the long store. Read only."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from investment_agent.domain.moving_averages import weeks
from investment_agent.domain.sideways import flat_now

from .price_history import PriceHistoryStore


def flat_board(data_dir: Path, symbols: list[str], now: datetime) -> dict:
    """rows: the flat tickers, the ones that crossed their MA10 most often first; short: too few sessions to say."""
    store = PriceHistoryStore(Path(data_dir))
    read = {s: [(d, float(c)) for d, c in (store.read(s) or {}).get("closes") or [] if float(c) > 0] for s in symbols}
    newest = max((c[-1][0] for c in read.values() if c), default=None)
    rows, short, checked = [], [], 0
    for symbol in symbols:
        closes = read[symbol]
        if not closes or closes[-1][0] != newest:
            continue
        got = flat_now([c for _, c in closes], [c for *_, c in weeks([(date.fromisoformat(d), c) for d, c in closes], now)])
        if got is None:
            short.append(symbol)
            continue
        checked += 1
        if got["flat"]:
            rows.append({"symbol": symbol, "close": closes[-1][1], **got})
    return {"date": newest, "checked": checked, "short": short, "missing": [s for s in symbols if not read[s] or read[s][-1][0] != newest],
            "rows": sorted(rows, key=lambda r: (-(r["week_changes"] or 0), -r["sessions"], r["symbol"]))}
