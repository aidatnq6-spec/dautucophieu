"""Mã có phân kỳ của danh sách theo dõi: MACD, RSI theo tuần và ngày (spec 2026-12-28-ma-co-phan-ky-design.md), from the long store. Read only."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from investment_agent.domain.macd_divergence import KINDS, stories

from .price_history import PriceHistoryStore

FRESH = 20   # sessions after the Confirm level was passed that a ticker stays listed


def divergence_board(data_dir: Path, symbols: list[str], now: datetime) -> dict:
    """For each kind, waiting: no close past the Confirm level yet, the nearest first; passed: past it within FRESH sessions, the latest first;
    older: past it before that."""
    store = PriceHistoryStore(Path(data_dir))
    read = {s: [(d, float(c)) for d, c in (store.read(s) or {}).get("closes") or [] if float(c) > 0] for s in symbols}
    newest = max((c[-1][0] for c in read.values() if c), default=None)
    kinds, missing = {k: {"waiting": [], "passed": [], "older": []} for k in KINDS}, []
    for symbol in symbols:
        closes = read[symbol]
        if not closes or closes[-1][0] != newest:
            missing.append(symbol)
            continue
        for kind, two in stories([(date.fromisoformat(d), c) for d, c in closes], now).items():
            mine = kinds[kind]
            for pair in two.values():
                if pair is None:
                    continue
                last = closes[-1][1]
                row = {"symbol": symbol, "close": last, "gap": float(pair["confirm"]["price"]) / last - 1, **pair}
                if pair["passed"] is None:
                    mine["waiting"].append(row)
                elif (ago := sum(d > pair["passed"] for d, _ in closes)) <= FRESH:
                    mine["passed"].append({**row, "sessions": ago})
                elif symbol not in mine["older"]:
                    mine["older"].append(symbol)
    for mine in kinds.values():
        mine["waiting"].sort(key=lambda r: (abs(r["gap"]), r["symbol"]))
        mine["passed"].sort(key=lambda r: (r["sessions"], r["symbol"]))
    return {"date": newest, "checked": len(symbols) - len(missing), "kinds": kinds, "missing": missing}
