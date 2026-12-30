"""RSI(14) with its own MA9 and EMA45 (Elliott, Bài 22; spec 2026-12-28-song-elliott-design.md), the lesson's "Biểu đồ Cường độ Xu hướng": RSI over MA9 over
EMA45 beside a Heiken Ashi candle over EMA6 > MA10 > MA30 is its strong rise, the other way its strong fall. It describes and foretells nothing."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime

from investment_agent.market.indicators import ema, rsi

from .elliott_frames import known
from .moving_averages import sma, weeks
from .pullback import BASE, layers

SHORT, LONG = 9, 45
DAYS, WEEKS = 10, 4              # bars without the agreement before it is told again
NEAR, AWAY = 5, 10               # RSI points: a return to EMA45 comes this near, from at least this far over it
LATELY, BEFORE, APART = 6, 12, 4  # bars the return may lie back, the strength before it, and between two returns


def lines(strength: Sequence[float | None]) -> tuple[list[float | None], list[float | None]]:
    """MA9 and EMA45 of an RSI, as TradingView draws them on it."""
    start = next((i for i, v in enumerate(strength) if v is not None), len(strength))
    read = list(strength[start:])
    return [None] * start + sma(read, SHORT), [None] * start + ema(read, LONG)


def side(strength: float | None, fast: float | None, base: float | None) -> str | None:
    if strength is None or fast is None or base is None:
        return None
    return "up" if strength > fast > base else "down" if strength < fast < base else None


def sides(strength: Sequence[float | None], fast: Sequence[float | None], base: Sequence[float | None]) -> list[str | None]:
    return [side(*v) for v in zip(strength, fast, base)]


def base_returns(strength: Sequence[float | None], fast: Sequence[float | None], base: Sequence[float | None]) -> list[int]:
    """The bars at which RSI crosses back over MA9 above EMA45, having come down to EMA45 from well over it without falling far through."""
    out: list[int] = []
    for i in range(BEFORE, len(strength)):
        if base[i - BEFORE] is None or fast[i - 1] is None or not (strength[i] > fast[i] and strength[i - 1] <= fast[i - 1] and strength[i] > base[i] and fast[i] > base[i] - 1):
            continue
        over = [strength[k] - base[k] for k in range(i - BEFORE, i)]
        if -NEAR < min(over[-LATELY:]) <= NEAR and max(over) >= AWAY and (not out or i - out[-1] >= APART):
            out.append(i)
    return out


def _first(held: Sequence[str | None], way: str, apart: int) -> list[int]:
    return [k for k in range(BASE, len(held)) if held[k] == way and way not in held[max(0, k - apart):k]]


def agreement_moments(day: dict, ends: Sequence[int], week: dict, strength: Sequence[float | None], weekly: Sequence[float | None]) -> dict[str, list[int]]:
    """day, week: {"open", "high", "low", "close"}, "open" None when a session has none; ends: the last session of each finished week; strength, weekly:
    their RSI. Without opens only the rule on closes is told."""
    fast, base = lines(strength)
    out = {"ell_rsi_base": base_returns(strength, fast, base)}
    if day["open"] is None:
        return out
    read = lambda bars: layers(*(bars[k] for k in ("open", "high", "low", "close")))  # noqa: E731
    sided, order = sides(weekly, *lines(weekly)), read(week)
    both = lambda one, two: [a if a == b else None for a, b in zip(one, two)]  # noqa: E731
    daily, whole = both(sides(strength, fast, base), read(day)), both(sided, order)
    falling = known(["down" in pair for pair in zip(sided, order)], ends, len(day["close"]))
    under = sma(day["close"], BASE)
    return out | {"ell_agree_up": _first(daily, "up", DAYS), "ell_agree_down": _first(daily, "down", DAYS),
                  "ell_agree_week_up": [ends[k] for k in _first(whole, "up", WEEKS)], "ell_agree_week_down": [ends[k] for k in _first(whole, "down", WEEKS)],
                  "ell_rsi_under": [k for k in range(1, len(strength)) if base[k - 1] is not None and strength[k - 1] <= base[k - 1] and strength[k] > base[k]
                                    and day["close"][k] < under[k] and falling[k]]}


def strength_now(rows: Sequence[tuple[date, float, float, float, float]], now: datetime) -> dict[str, dict | None]:
    """rows: (day, open, high, low, close) of finished sessions, oldest first. The last finished day and week: RSI, its MA9 (fast) and EMA45 (base), the side
    they stand in and the side the price's averages do; None for a frame with too few bars for EMA45."""
    done, start = [], 0
    for end, monday, close in weeks([(r[0], r[4]) for r in rows], now):
        part, start = rows[start:end + 1], end + 1
        done.append((monday, part[0][1], max(r[2] for r in part), min(r[3] for r in part), close))
    out: dict[str, dict | None] = {}
    for name, bars in (("day", list(rows)), ("week", done)):
        strength = rsi([b[4] for b in bars])
        last = [line[-1] if line else None for line in (strength, *lines(strength))]
        out[name] = None if last[2] is None else {**dict(zip(("rsi", "fast", "base"), (round(v, 1) for v in last))), "side": side(*last),
                                                 "layers": layers(*([b[k] for b in bars] for k in range(1, 5)))[-1], "bar": bars[-1][0].isoformat()}
    return out


def rsi_points(times: Sequence, closes: Sequence[float]) -> list[dict]:
    """The chart's RSI pane: v, and ma (MA9) and base (EMA45) once each has its bars."""
    strength = rsi(list(closes))
    return [{"t": t, "v": round(v, 2)} | {k: round(x, 2) for k, x in (("ma", m), ("base", b)) if x is not None}
            for t, v, m, b in zip(times, strength, *lines(strength)) if v is not None]
