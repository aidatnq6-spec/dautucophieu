"""Sóng Elliott, Bài 17 (spec 2026-12-28-song-elliott-design.md): MACD and the long Stochastic name the side, the short one the dip inside it; and breaks and additions by
where the long one stands. Measured beside the chart; never a reminder to buy or sell."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from investment_agent.market.indicators import macd

from .donchian import edges, first_outs
from .elliott_breaks import LONG, SHORT, crosses_up, place, smooth
from .elliott_frames import known
from .macd_divergence import thirds

LONG_SIGNAL = 3          # the lesson gives no number: the mean the long Stochastic is read against
CALM, HOT = (40, 60), 80


def lines_of(high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> tuple[list, list, list, list, list, list]:
    """MACD and its signal, the long Stochastic and its own, the short one and its own."""
    line, signal = macd(list(close))
    long_, short = smooth(place(high, low, close, LONG[0]), LONG[1]), smooth(place(high, low, close, SHORT[0]), SHORT[1])
    return line, signal, long_, smooth(long_, LONG_SIGNAL), short, smooth(short, SHORT[2])


def crosses_down(line: Sequence[float | None], signal: Sequence[float | None]) -> list[int]:
    turned = lambda values: [None if v is None else -v for v in values]  # noqa: E731
    return crosses_up(turned(line), turned(signal))


def phases(high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> list[tuple[str, int] | None]:
    """For each session the side MACD and the long Stochastic agree on, "up" or "down", and the lesson's step: 1 they agree, 2 the short one has crossed
    against them, 3 it has crossed back; from 3 the next crossing against them is 2 again. None while they do not agree."""
    line, signal, long_, slow, short, quick = lines_of(high, low, close)
    ups, downs = set(crosses_up(short, quick)), set(crosses_down(short, quick))
    out: list[tuple[str, int] | None] = []
    for i in range(len(close)):
        side = None
        if signal[i] is not None and slow[i] is not None:
            side = "up" if line[i] > signal[i] and long_[i] > slow[i] else "down" if line[i] < signal[i] and long_[i] < slow[i] else None
        if side is None:
            out.append(None)
            continue
        step = out[-1][1] if out and out[-1] and out[-1][0] == side else 1
        against, along = (downs, ups) if side == "up" else (ups, downs)
        out.append((side, 2 if step != 2 and i in against else 3 if step == 2 and i in along else step))
    return out


def phase_now(rows: Sequence[tuple[date, float, float, float, float]]) -> dict | None:
    """rows: (day, open, high, low, close) of finished sessions, oldest first. The step of the last one: since, the first day the two agreed; at, the day the
    step began; macd, long: which way each stands. None with too few sessions for a signal line."""
    high, low, close = ([r[k] for r in rows] for k in (2, 3, 4))
    line, signal, long_, slow, *_ = lines_of(high, low, close)
    if not rows or signal[-1] is None or slow[-1] is None:
        return None
    steps, last = phases(high, low, close), len(rows) - 1
    now, way = steps[last], lambda a, b: "up" if a > b else "down" if a < b else None
    began = lambda same: rows[next((i + 1 for i in range(last, -1, -1) if not same(steps[i])), 0)][0].isoformat() if now else None  # noqa: E731
    return {"side": now and now[0], "step": now and now[1], "since": began(lambda p: p and p[0] == now[0]), "at": began(lambda p: p == now),
            "macd": way(line[-1], signal[-1]), "long": way(long_[-1], slow[-1])}


def _begins(steps: Sequence[tuple[str, int] | None], side: str) -> list[int]:
    return [i for i in range(1, len(steps)) if steps[i] == (side, 3) and steps[i - 1] != (side, 3)]


def phase_moments(day: dict, ends: Sequence[int], week: dict, pivots: Sequence[dict]) -> dict[str, list[int]]:
    """day, week: {"high", "low", "close"}; ends: the last session of each finished week; pivots: swings of the daily closes."""
    high, low, close = day["high"], day["low"], day["close"]
    line, signal, long_, _, short, quick = lines_of(high, low, close)
    steps, ups = phases(high, low, close), [i for i in crosses_up(short, quick) if signal[i] is not None]
    over = known([None if e is None else c > sum(e) / 2 for e, c in zip(edges(week["high"], week["low"]), week["close"])], ends, len(close))
    outs = [k for k, way in first_outs(edges(high, low), close) if way == "up" and signal[k] is not None and line[k] > signal[k] and long_[k] is not None]
    third = thirds(close, ends, macd(list(week["close"]))[0], pivots)
    return {"ell_buy_third": _begins(steps, "up"), "ell_sell_third": _begins(steps, "down"), "ell_sto_against": [i for i in ups if 0 < line[i] < signal[i] and line[i] < line[i - 1]],
            "ell_break_calm": [k for k in outs if CALM[0] <= long_[k] <= CALM[1]], "ell_add_hot": [i for i in ups if over[i] and long_[i] is not None and long_[i] > HOT],
            "ell_low_third": third["low"], "ell_high_third": third["high"]}
