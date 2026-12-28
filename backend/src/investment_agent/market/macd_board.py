"""Mã có phân kỳ MACD tuần của danh sách theo dõi (DHE cao cấp, Bài 02, spec 2026-12-28-phan-ky-macd-tuan-design.md), from the long store. Read only."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from investment_agent.domain.macd_divergence import story

from .price_history import PriceHistoryStore

FRESH = 20   # sessions after the Confirm level was passed that a ticker stays listed


def macd_board(data_dir: Path, symbols: list[str], now: datetime) -> dict:
    """waiting: no close past the Confirm level yet, the nearest first; passed: past it within FRESH sessions, the latest first; older: past it before that."""
    store = PriceHistoryStore(Path(data_dir))
    read = {s: [(d, float(c)) for d, c in (store.read(s) or {}).get("closes") or [] if float(c) > 0] for s in symbols}
    newest = max((c[-1][0] for c in read.values() if c), default=None)
    waiting, passed, older, missing = [], [], [], []
    for symbol in symbols:
        closes = read[symbol]
        if not closes or closes[-1][0] != newest:
            missing.append(symbol)
            continue
        for pair in story([(date.fromisoformat(d), c) for d, c in closes], now).values():
            if pair is None:
                continue
            last = closes[-1][1]
            row = {"symbol": symbol, "close": last, "gap": float(pair["confirm"]["price"]) / last - 1, **pair}
            if pair["passed"] is None:
                waiting.append(row)
            elif (ago := sum(d > pair["passed"] for d, _ in closes)) <= FRESH:
                passed.append({**row, "sessions": ago})
            elif symbol not in older:
                older.append(symbol)
    return {"date": newest, "checked": len(symbols) - len(missing), "waiting": sorted(waiting, key=lambda r: (abs(r["gap"]), r["symbol"])),
            "passed": sorted(passed, key=lambda r: (r["sessions"], r["symbol"])), "older": older, "missing": missing}
