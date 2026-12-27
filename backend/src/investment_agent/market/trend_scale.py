"""Kho giá Xu hướng (data/trend-sources) on one scale (owner, 27/12/2026; spec 2026-12-27-gia-xu-huong-dieu-chinh): after a dividend or a
split the source rescales a ticker's whole past, while a refresh reads only the last 60 days. A past on another scale looks like a jump:
14 of 59 watched tickers had one, up to twice the real price, under their MACD, falls and three-month changes.

A series out of scale is read again whole from the source; only the closes older than the source are carried over by the factor."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Callable

from .price_history import PriceHistoryStore
from .series import SeriesStore

GAP, STEP, SESSIONS = 0.005, 0.011, 5  # over 0.5% and more than a rounded hundredth, on more than five sessions
KEEP = 0.9                             # a whole read with fewer closes than this share of the stored ones is not trusted
JOIN = 60                              # sessions both have, to join the closes older than the source (VNDirect begins in 2013)
PER_NIGHT = 40


def out_of_scale(points: list[tuple[datetime, float]], closes: list[list[str]]) -> bool:
    """points: the trend store's; closes: the long store's [[ISO day, close]]."""
    known = {d: float(c) for d, c in closes}
    off = 0
    for t, v in points:
        other = known.get(t.date().isoformat())
        if other and abs(v - other) > STEP and abs(v / other - 1) > GAP:
            off += 1
    return off > SESSIONS


def _older(points: list[tuple[datetime, float]], whole: list[tuple[datetime, str]]) -> list[tuple[datetime, str]]:
    """The stored closes from before the source begins, on its scale now: a rescaling multiplies the whole past by one factor, so the first
    common sessions must all show the same one, to the rounding of a price. Without it nothing is worked out."""
    first = whole[0][0]
    old = [p for p in points if p[0] < first and p[1] > 0]
    if not old:
        return []
    now = {t: float(v) for t, v in whole}
    common = [(v, now[t]) for t, v in points if t in now][:JOIN]
    factor = sum(b for _, b in common) / sum(a for a, _ in common) if common else 0
    if len(common) < JOIN or any(abs(b - a * factor) > STEP for a, b in common):
        raise ValueError("the older closes are not one factor away from the source's")
    return [(t, f"{v * factor:.4f}") for t, v in old]


def reload(store: SeriesStore, key: str, fetch: Callable[[date], list]) -> None:
    """The series from its first stored day, as the source has it now; what is stored stays when the source gives much less."""
    points = store.read(key)
    whole = sorted((p for p in fetch(points[0][0].date()) if float(p[1]) > 0), key=lambda p: p[0])
    if not whole or len(whole) < KEEP * sum(t >= whole[0][0] for t, _ in points):
        raise ValueError(f"{key}: {len(whole)} closes read, {len(points)} stored")
    store.replace(key, _older(points, whole) + whole)


def realign(data_dir: Path, *, fetch: Callable, today: date, sleep: Callable[[float], None], limit: int = PER_NIGHT, pace: float = 0.5) -> dict:
    """fetch(symbol, start, end) -> [(datetime, close)]. Tickers only: an index is never rescaled."""
    store, long = SeriesStore(Path(data_dir) / "trend-sources"), PriceHistoryStore(Path(data_dir))
    checked, wrong = 0, []
    for path in sorted(store.root.glob("*-1d.json")):
        symbol = path.stem.removesuffix("-1d")
        closes = (long.read(symbol) or {}).get("closes") if symbol.isalnum() else None  # DXY-ecb is no ticker
        if not closes:
            continue
        checked += 1
        if out_of_scale(store.read(path.stem), closes):
            wrong.append(symbol)
    reloaded, failed = 0, {}
    for i, symbol in enumerate(wrong[:limit]):
        if i:
            sleep(pace)
        try:
            reload(store, f"{symbol}-1d", lambda start, s=symbol: fetch(s, start, today))
            reloaded += 1
        except Exception as exc:  # noqa: BLE001 - counted; tried again the next night
            failed[symbol] = type(exc).__name__
    return {"checked": checked, "reloaded": reloaded, "failed": failed, "left": max(0, len(wrong) - limit)}
