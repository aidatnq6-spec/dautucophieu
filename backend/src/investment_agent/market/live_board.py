"""Bảng giá và biểu đồ on Xu hướng: prices during the session for the indices and the watchlist, and candles with MACD/RSI for
one ticker, from Vnstock's free tier.

Stocks come from the price board in one call (đồng, shown in thousands like the exchanges' boards). The board does not serve
indices, so VNINDEX and VN30 are read from minute bars: the last bar is the level, the last bar of the previous session the
reference. A ticker not yet traded today has no price; the reference is never shown as a price. Candles are cached in
data/chart/<MÃ>-<khung>.json; the saved copy is shown, dated, when the source fails.
"""

import json
import os
import re
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Callable

from investment_agent.market.indicators import macd, rsi

VN = timezone(timedelta(hours=7))
INDICES = ("VNINDEX", "VN30")
THOUSAND = Decimal(1000)
OPEN, CLOSE = time(9, 0), time(15, 0)
INTERVALS = {"1D": timedelta(days=3650), "1H": timedelta(days=365)}
# How long saved candles stay fresh: the last bar moves during the session.
FRESH = {("1D", True): timedelta(minutes=10), ("1D", False): timedelta(hours=6),
         ("1H", True): timedelta(minutes=2), ("1H", False): timedelta(hours=1)}
_SYMBOL = re.compile(r"^[A-Z0-9]{1,10}$")


def in_session(now: datetime) -> bool:
    local = now.astimezone(VN)
    return local.weekday() < 5 and OPEN <= local.time() <= CLOSE


def _dec(value) -> Decimal | None:
    try:
        d = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return d if d.is_finite() and d > 0 else None


def _s(d: Decimal | None) -> str | None:
    return None if d is None else format(d.normalize(), "f")


def _row(symbol, kind, price, ref, *, ceiling=None, floor=None, high=None, low=None, volume=None, when=None) -> dict:
    change = price - ref if price is not None and ref is not None else None
    return {"symbol": symbol, "kind": kind, "price": _s(price), "ref": _s(ref), "change": _s(change) if change is None or change else "0",
            "change_pct": format((change / ref).quantize(Decimal("0.0001"), ROUND_HALF_UP), "f") if change is not None else None,
            "ceiling": _s(ceiling), "floor": _s(floor), "high": _s(high), "low": _s(low), "volume": volume, "time": when}


def _index_row(symbol: str, points: list[tuple[datetime, str]]) -> dict | None:
    if not points:
        return None
    last_time, last = points[-1]
    previous = [p for t, p in points if t.astimezone(VN).date() < last_time.astimezone(VN).date()]
    return _row(symbol, "index", _dec(last), _dec(previous[-1]) if previous else None, when=last_time.astimezone(VN).isoformat())


def build_board(symbols: list[str], *, board: Callable[[list[str]], list[dict]], index_minutes: Callable[[str], list[tuple[datetime, str]]],
                now: datetime) -> dict:
    rows, missing, errors = [], [], []
    for index in INDICES:
        try:
            row = _index_row(index, index_minutes(index))
        except Exception:
            row = None
            errors.append(f"Không đọc được {index} (nguồn lỗi)")
        rows.append(row) if row else missing.append(index)
    try:
        found = {str(r.get("symbol")).upper(): r for r in board(list(symbols))}
    except Exception:
        found = None
        errors.append("Không đọc được bảng giá cổ phiếu (nguồn lỗi)")
    for symbol in symbols if found is not None else []:
        r = found.get(symbol)
        if r is None:
            missing.append(symbol)
            continue
        k = lambda field: (_dec(r.get(field)) / THOUSAND) if _dec(r.get(field)) else None  # noqa: E731 - đồng to thousand đồng
        volume = r.get("accumulated_volume")
        rows.append(_row(symbol, "stock", k("match_price"), k("ref_price"), ceiling=k("ceiling"), floor=k("floor"), high=k("highest"),
                         low=k("lowest"), volume=int(volume) if isinstance(volume, (int, float)) and volume == volume else None,
                         when=str(r.get("trading_date") or "") or None))
    return {"as_of": now.isoformat(), "session_open": in_session(now), "rows": rows, "missing": missing, "errors": errors}


class ChartStore:
    def __init__(self, data_dir: Path):
        self.root = Path(data_dir) / "chart"

    def _path(self, symbol: str, interval: str) -> Path:
        if not _SYMBOL.fullmatch(symbol) or interval not in INTERVALS:
            raise ValueError("invalid chart key")
        return self.root / f"{symbol}-{interval}.json"

    def read(self, symbol: str, interval: str) -> dict | None:
        path = self._path(symbol, interval)
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def save(self, symbol: str, interval: str, record: dict) -> None:
        """Atomic, through a temporary file of its own: two requests saving the same candles at once once shared one name and the
        second rename failed (27/11/2026)."""
        import tempfile
        self.root.mkdir(parents=True, exist_ok=True)
        path = self._path(symbol, interval)
        fd, tmp = tempfile.mkstemp(dir=self.root, prefix=f"{path.stem}.", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(json.dumps(record))
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


def _key(when: datetime, interval: str):
    """Daily bars by date; hourly bars as Vietnam wall-clock seconds, so the chart's axis reads in Hà Nội time."""
    local = when.astimezone(VN) if when.tzinfo else when
    if interval == "1D":
        return local.date().isoformat()
    return int(local.replace(tzinfo=timezone.utc).timestamp())


def _bars(raw: list[dict], interval: str) -> list[dict]:
    out = {}
    for r in raw:
        prices = [_dec(r.get(f)) for f in ("open", "high", "low", "close")]
        if any(p is None for p in prices) or prices[1] < max(prices) or prices[2] > min(prices):
            continue  # inconsistent row: dropped, never repaired
        when = r["time"] if isinstance(r["time"], datetime) else datetime.combine(r["time"], time()) if isinstance(r["time"], date) else None
        if when is None:
            continue
        o, h, lo, c = (_s(p) for p in prices)
        out[_key(when, interval)] = {"t": _key(when, interval), "o": o, "h": h, "l": lo, "c": c, "v": int(r.get("volume") or 0)}
    return [out[k] for k in sorted(out)]


APART = 0.005  # an hourly candle may pass its daily one by this much, for rounding


def _in_daily(bars: list[dict], daily: list[dict], today: str) -> tuple[list[dict], list[str]]:
    """(the hourly candles of sessions that lie in their daily candle, the days left out). A session on another price scale, as before a dividend, or
    without a daily candle is left out whole; today's daily candle is not final, so today is not checked."""
    by_day, sessions = {b["t"]: b for b in daily}, {}
    for b in bars:
        sessions.setdefault(datetime.fromtimestamp(b["t"], timezone.utc).date().isoformat(), []).append(b)

    def fits(day: str) -> bool:
        d = by_day.get(day)
        return day >= today or (d is not None and all(float(b["h"]) <= float(d["h"]) * (1 + APART) and float(b["l"]) >= float(d["l"]) * (1 - APART) for b in sessions[day]))
    dropped = [day for day in sessions if not fits(day)]
    return [b for day, rows in sessions.items() if day not in dropped for b in rows], dropped


def hour_bars(fetch: Callable, symbol: str, start: date, today: date, index: bool) -> tuple[list[dict], list[str]]:
    """The source's hourly candles that lie in their daily ones, and the days left out."""
    bars = _bars(fetch(symbol, "1H", start, today, index), "1H")
    if index or not bars:  # an index has no dividend to be adjusted for
        return bars, []
    return _in_daily(bars, _bars(fetch(symbol, "1D", start, today, index), "1D"), today.isoformat())


def _indicators(bars: list[dict]) -> tuple[list[dict], list[dict]]:
    closes = [float(b["c"]) for b in bars]
    line, signal = macd(closes)
    strength = rsi(closes)
    m = [{"t": b["t"], "macd": round(a, 4), "signal": round(s, 4), "hist": round(a - s, 4)}
         for b, a, s in zip(bars, line, signal) if a is not None and s is not None]
    r = [{"t": b["t"], "v": round(v, 2)} for b, v in zip(bars, strength) if v is not None]
    return m, r


def _period(day: str, interval: str) -> str:
    d = date.fromisoformat(day)
    return (d - timedelta(days=d.weekday())).isoformat() if interval == "1W" else d.replace(day=1).isoformat()


def regroup(daily: dict, interval: str) -> dict:
    """Weekly (keyed by the week's Monday) or monthly (by its first day) bars built from the daily ones: first open, highest high,
    lowest low, last close, summed volume; a close line keeps each period's last close. MACD and RSI on the new closes."""
    groups: dict[str, list[dict]] = {}
    for b in daily["bars"]:
        groups.setdefault(_period(b["t"], interval), []).append(b)
    bars = []
    for t, rows in groups.items():
        if "o" in rows[0]:
            bars.append({"t": t, "o": rows[0]["o"], "h": _s(max(Decimal(r["h"]) for r in rows)), "l": _s(min(Decimal(r["l"]) for r in rows)),
                         "c": rows[-1]["c"], "v": sum(r.get("v") or 0 for r in rows)})
        else:
            bars.append({"t": t, "c": rows[-1]["c"]})
    m, r = _indicators(bars) if bars else ([], [])
    return {**daily, "interval": interval, "bars": bars, "macd": m, "rsi": r}


def chart(store: ChartStore, symbol: str, interval: str, *, fetch: Callable, now: datetime, index: bool) -> dict:
    saved = store.read(symbol, interval)
    fresh_for = FRESH[(interval, in_session(now))]
    if saved and now - datetime.fromisoformat(saved["fetched_at"]) < fresh_for:
        record, stale = saved, False
    else:
        try:
            start, today = (now - INTERVALS[interval]).astimezone(VN).date(), now.astimezone(VN).date()
            more = {}
            if interval == "1H":
                bars, more["dropped"] = hour_bars(fetch, symbol, start, today, index)
            else:
                bars = _bars(fetch(symbol, interval, start, today, index), interval)
            if not bars:
                raise ValueError("no bars")
            record, stale = {"symbol": symbol, "interval": interval, "bars": bars, "fetched_at": now.isoformat(), "source": "vndirect", **more}, False
            try:
                store.save(symbol, interval, record)
            except OSError:
                pass  # the candles were read: shown now, saved by a later request
        except Exception:
            if not saved:
                return {"symbol": symbol, "interval": interval, "bars": [], "macd": [], "rsi": [], "fetched_at": None, "stale": False,
                        "reason": "Không đọc được dữ liệu nến (nguồn lỗi)"}
            record, stale = saved, True
    m, r = _indicators(record["bars"])
    return {"symbol": symbol, "interval": interval, "bars": record["bars"], "macd": m, "rsi": r, "fetched_at": record["fetched_at"],
            "stale": stale, "reason": None, "unit": "điểm" if index else "nghìn đồng",
            **({"dropped": record.get("dropped", [])} if interval == "1H" else {})}
