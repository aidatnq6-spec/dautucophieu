"""The reversal rules of the advanced course's Bài 06 (spec 2026-12-28-cho-hoi-roi-ban-design.md) for Kiểm chứng quy tắc kỹ thuật: where RSI stands when a
neckline or an old low is lost, patterns with a divergence, reversal candles by week and by day, the week's Stochastic. Each session is one it was known at."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Sequence

from investment_agent.market.indicators import macd

from .divergence import BESIDE, WEAKER
from .lesson_intensity import stochastic
from .lesson_patterns import WAIT, doubles, heads

COLD, WARM_WEEK = 30, 60        # daily RSI already oversold, on the whole number shown; the week's RSI past its middle zone
LEG = 0.20                      # a candle turns something only after a rise or fall this large
WEEKS_BACK, DAYS_BACK = 12, 60  # bars that rise or fall is looked for in; the candle's own high or low is their farthest
SHADOW, PART = 2, 0.6           # a long shadow: this many bodies, and this part of the whole candle
SOLD_OUT = 20                   # the week's Stochastic
NEW_HIGH, EACH = 60, 20         # a close over this many sessions' closes, told once in EACH sessions


def turns(opens: Sequence[float], high: Sequence[float], low: Sequence[float], close: Sequence[float], back: int) -> tuple[list[int], list[int]]:
    """Bars with a reversal candle at a top, and at a bottom: the body swallows the one before it, or a long shadow stands on the far side."""
    tops, bottoms = [], []
    for k in range(back, len(close)):
        body, whole = abs(close[k] - opens[k]), high[k] - low[k]
        if not whole:
            continue
        over, under = high[k] - max(close[k], opens[k]), min(close[k], opens[k]) - low[k]
        long = lambda v: v >= SHADOW * body and v >= PART * whole  # noqa: E731,B023
        if close[k] / min(close[k - back:k]) - 1 >= LEG and high[k] >= max(high[k - back:k]):
            if long(over) or (close[k] < opens[k] and close[k - 1] > opens[k - 1] and opens[k] >= close[k - 1] and close[k] <= opens[k - 1]):
                tops.append(k)
        elif close[k] / max(close[k - back:k]) - 1 <= -LEG and low[k] <= min(low[k - back:k]):
            if long(under) or (close[k] > opens[k] and close[k - 1] < opens[k - 1] and opens[k] <= close[k - 1] and close[k] >= opens[k - 1]):
                bottoms.append(k)
    return tops, bottoms


def _beside(line: Sequence[float | None], at: int) -> list[float]:
    return [v for v in line[max(0, at - BESIDE):at + BESIDE + 1] if v is not None]


def _weaker(lines: Sequence[Sequence[float | None]], a: int, z: int, high: bool) -> bool:
    """Every line's peak (trough) beside z is lower (higher) than beside a."""
    pick, way = (max, 1) if high else (min, -1)
    pairs = [(_beside(line, a), _beside(line, z)) for line in lines]
    return all(u and w and way * pick(w) < way * pick(u) for u, w in pairs)


def week_lows(closes: Sequence[float], pivots: Sequence[dict], ends: Sequence[int], weekly: Sequence[float | None]) -> list[int]:
    """A lower low with the week's RSI higher, told at the first close over the high between, within WAIT sessions of both being known."""
    lows, out = [p for p in pivots if p["kind"] == "low"], []

    def floor(at: int) -> float | None:
        k = bisect_left(ends, at)
        return min((v for v in weekly[max(0, k - 1):k + 1] if v is not None), default=None)
    for a, z in zip(lows, lows[1:]):
        x, y, k = floor(a["at"]), floor(z["at"]), bisect_left(ends, z["at"])
        if k == len(ends) or x is None or y is None or z["price"] >= a["price"] or y < x + WEAKER:
            continue
        known, top = max(z["known"], ends[k]), max(closes[a["at"]:z["at"] + 1])
        if (i := next((i for i in range(known, min(len(closes), known + WAIT)) if closes[i] > top), None)) is not None:
            out.append(i)
    return out


def reversal_moments(day: dict, pivots: Sequence[dict], strength: Sequence[float | None], lost: Iterable[int], ends: Sequence[int], week: dict,
                     weekly: Sequence[float | None], grid: Iterable[int]) -> dict[str, list[int]]:
    """day, week: {"open", "high", "low", "close"}, "open" None when a session has none, and then no candle is read; lost: the closes under an old low;
    ends, weekly: the last session and RSI of each finished week; grid: the sessions a state is read at."""
    c, lines = day["close"], (strength, macd(day["close"])[0])
    number = lambda i: None if strength[i] is None else int(strength[i] + 0.5)  # noqa: E731
    of_week = lambda line, i: line[k - 1] if (k := bisect_right(ends, i)) else None  # noqa: E731
    out: dict[str, set[int]] = {k: set() for k in ("neck_split", "neck_mid", "neck_cold", "low_cold", "double_low_split", "pattern_week_hot", "week_split_ok", "week_turn_top", "week_turn_low",
                                                    "day_turn_top", "week_sto20", "high_week_behind")}
    risen = set()
    for h in heads(c, pivots):
        i = h["on"]
        if (h["kind"], h["way"]) == ("low", "up"):
            risen.add(i)
        elif (h["kind"], h["way"]) == ("high", "down"):
            if _weaker(lines, h["left"], h["head"], True):
                out["neck_split"].add(i)
            if number(i) is not None:
                out["neck_cold" if number(i) <= COLD else "neck_mid"].add(i)
    for d in doubles(c, pivots):
        if (d["kind"], d["way"]) == ("low", "up"):
            risen.add(d["on"])
            if _weaker(lines, d["first"], d["second"], False):
                out["double_low_split"].add(d["on"])
    out["pattern_week_hot"] = {i for i in risen if (of_week(weekly, i) or 0) >= WARM_WEEK}
    out["low_cold"] = {i for i in lost if number(i) is not None and number(i) <= COLD}
    out["week_split_ok"] = set(week_lows(c, pivots, ends, weekly))
    sto = stochastic(week["high"], week["low"], week["close"])
    out["week_sto20"] = {i for i in grid if (v := of_week(sto, i)) is not None and v <= SOLD_OUT}
    line, signal = macd(week["close"])
    last = -EACH
    for i in range(NEW_HIGH, len(c)):
        if i - last >= EACH and c[i] > max(c[i - NEW_HIGH:i]) and (s := of_week(signal, i)) is not None:
            last = i
            if of_week(line, i) < s:
                out["high_week_behind"].add(i)
    if day["open"] is not None:
        parts = [b[k] for b in (week, day) for k in ("open", "high", "low", "close")]
        tops, bottoms = turns(*parts[:4], WEEKS_BACK)
        out["week_turn_top"], out["week_turn_low"] = {ends[k] for k in tops}, {ends[k] for k in bottoms}
        out["day_turn_top"] = set(turns(*parts[4:], DAYS_BACK)[0])
    return {k: sorted(v) for k, v in out.items()}
