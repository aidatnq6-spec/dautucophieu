"""Chờ vượt đỉnh sóng 1 of the watch list (spec 2026-12-28-song-elliott-design.md, bước 2), from the long store. Read only."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from investment_agent.domain.elliott import wave_now

from .price_history import PriceHistoryStore


def told_wave(days: Sequence[str], closes: Sequence[float]) -> dict | None:
    """domain.elliott.wave_now with the sessions as days; gap: the first wave's high against the last close."""
    wave = wave_now(closes)
    if wave is None:
        return None
    turn = lambda p: {"t": days[p["at"]], "price": p["price"]}  # noqa: E731
    return {"state": wave["state"], "before": turn(wave["before"]), "regained": wave["regained"], "start": turn(wave["start"]), "top": turn(wave["top"]), "low": turn(wave["low"]), "given": wave["given"],
            "gap": wave["top"]["price"] / closes[-1] - 1, "passed": None if wave["passed"] is None else days[wave["passed"]],
            "sessions": wave["sessions"], "fell": wave["fell"]}


def wave_board(data_dir: Path, symbols: list[str]) -> dict:
    """waiting: no close over the first wave's high yet, the nearest first; passed: over it within 20 sessions, the latest first."""
    store = PriceHistoryStore(Path(data_dir))
    read = {s: [(d, float(c)) for d, c in (store.read(s) or {}).get("closes") or [] if float(c) > 0] for s in symbols}
    newest = max((c[-1][0] for c in read.values() if c), default=None)
    rows: dict[str, list[dict]] = {"waiting": [], "passed": []}
    missing = []
    for symbol, kept in read.items():
        if not kept or kept[-1][0] != newest:
            missing.append(symbol)
            continue
        days, closes = zip(*kept)
        if wave := told_wave(days, closes):
            rows[wave["state"]].append({"symbol": symbol, "close": closes[-1], **wave})
    rows["waiting"].sort(key=lambda r: (r["gap"], r["symbol"]))
    rows["passed"].sort(key=lambda r: (r["sessions"], r["symbol"]))
    return {"date": newest, "checked": len(read) - len(missing), **rows, "missing": missing}
