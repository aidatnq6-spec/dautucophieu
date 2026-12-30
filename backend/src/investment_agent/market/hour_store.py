"""Kho nến giờ (Elliott, Bài 10; spec 2026-10-25-xu-huong-design.md): VNDirect keeps about six months of hourly candles, so each session's are stored in
data/hours/<MÃ>.json after the close. Every run reads the source's six months whole: after a dividend it rescales them, and the older ones stored are
carried over by the one factor between the two. Never read together with data/intraday, whose stock series came from Vnstock on other scales."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

from .live_board import INTERVALS, VN, hour_bars
from .trend_scale import JOIN, STEP

AT_ONCE = 4
DOWN = 8        # failures before any answer: the source is down, the rest is not asked


class HourError(ValueError):
    """No wait cures it. What is stored stays."""
    code = "HOURS_SCALE"


def _day(bar: dict) -> str:
    return datetime.fromtimestamp(bar["t"], timezone.utc).date().isoformat()  # a bar's t is Hà Nội's clock written as UTC


def chart_key(on: date) -> str | int:
    """The time of a candle as chart() keys it: a day, or the seconds of an hour on Hà Nội's clock."""
    return int(on.replace(tzinfo=timezone.utc).timestamp()) if isinstance(on, datetime) else on.isoformat()


def joined(old: list[dict], new: list[dict], dropped: Sequence[str]) -> list[dict]:
    """new, and before it the old candles the source no longer has, on its scale. dropped: the days of new that do not fit their daily candle, not to be
    taken from old either. Old candles with nothing in common with new are left: no RSI runs over a hole of months."""
    now = {b["t"]: b for b in new}
    kept = [b for b in old if b["t"] not in now and _day(b) not in dropped]
    common = [(float(b["c"]), float(now[b["t"]]["c"])) for b in old if b["t"] in now][:JOIN]
    if not kept or not common:
        return new
    if any(a != b for a, b in common):
        factor = sum(b for _, b in common) / sum(a for a, _ in common)
        if len(common) < JOIN or any(abs(b - a * factor) > STEP for a, b in common):
            raise HourError("the older candles are not one factor away from the source's")
        kept = [{**b, **{k: f"{float(b[k]) * factor:.4f}" for k in "ohlc"}} for b in kept]
    return sorted([*kept, *new], key=lambda b: b["t"])


class HourStore:
    def __init__(self, data_dir: Path):
        self.root = Path(data_dir) / "hours"

    def _path(self, symbol: str) -> Path:
        if not symbol.isalnum():
            raise ValueError("invalid symbol")
        return self.root / f"{symbol}.json"

    def read(self, symbol: str) -> dict | None:
        path = self._path(symbol)
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def closes(self, symbol: str) -> list[tuple[datetime, float]]:
        return [(datetime.fromtimestamp(b["t"], timezone.utc).replace(tzinfo=VN), float(b["c"])) for b in (self.read(symbol) or {}).get("bars", [])]

    def save(self, symbol: str, bars: list[dict], now: datetime) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self._path(symbol)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"symbol": symbol, "source": "vndirect", "fetched_at": now.isoformat(), "bars": bars}), encoding="utf-8")
        os.replace(tmp, path)


def sync_hours(data_dir: Path, rows: list[tuple[str, bool]], fetch: Callable, *, today: date, now: datetime, pause: float, sleep: Callable[[float], None]) -> dict[str, str]:
    """rows: (symbol, whether an index); fetch(symbol, interval, start, end, index) -> candles. Run after the close. Returns what failed, tried twice."""
    store, start = HourStore(data_dir), today - INTERVALS["1H"]

    def stored(symbol: str) -> list[dict]:
        return (store.read(symbol) or {}).get("bars", [])

    def once(todo: list[tuple[str, bool]]) -> dict[str, Exception]:
        failed, answered = {}, []

        def one(row: tuple[str, bool]) -> None:
            symbol, index = row
            try:
                if not answered and len(failed) >= DOWN:
                    raise next(iter(failed.values()))
                bars, dropped = hour_bars(fetch, symbol, start, today, index)
                answered.append(symbol)
                if bars:
                    store.save(symbol, joined(stored(symbol), bars, dropped), now)
            except Exception as exc:  # noqa: BLE001 - one ticker never stops the others
                failed[symbol] = exc
        with ThreadPoolExecutor(AT_ONCE) as pool:
            list(pool.map(one, todo))
        return failed

    failed = once([r for r in rows if not (bars := stored(r[0])) or _day(bars[-1]) < today.isoformat()])
    again = [r for r in rows if r[0] in failed and not getattr(failed[r[0]], "code", None)]
    if again:
        sleep(pause)
        failed = {s: e for s, e in failed.items() if s not in dict(again)} | once(again)
    return {s: f"error:{type(e).__name__}" for s, e in sorted(failed.items())}
