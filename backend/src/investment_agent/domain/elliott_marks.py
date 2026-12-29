"""Sóng Elliott, Bài 08 (spec 2026-12-28-song-elliott-design.md): what the lesson reads in Fibonacci marks, in the temporary channel of a third wave, in
the channel of a correction and in the count of rising weeks. Events only, each known on its day; they are measured, not followed."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from .elliott import SMALL
from .swings import swings

MARKS = {"ell_mark_138": 1.382, "ell_mark_2": 2.0}
FIBONACCI = frozenset({5, 8, 13, 21, 34, 55})     # the lesson watches from the fifth candle
BACK_WITHIN, TOUCH = 20, 0.01                     # sessions after the channel was left, and how near its edge the low must come: the lesson gives words only


def _dips(pivots: Sequence[dict]) -> Iterator[tuple[dict, dict]]:
    """(high, low) of every dip that kept the low its rise began at."""
    return ((h, low) for a, h, low in zip(pivots, pivots[1:], pivots[2:]) if a["kind"] == "low" and low["price"] > a["price"])


def _reached(closes: Sequence[float], high: dict, low: dict, times: float) -> int | None:
    goal = low["price"] + times * (high["price"] - low["price"])
    on = next((i for i in range(low["known"], len(closes)) if closes[i] >= goal or closes[i] < low["price"]), None)
    return on if on is not None and closes[on] >= goal else None


def _temporary(closes: Sequence[float], first: dict, low: dict) -> tuple[int | None, int | None]:
    """The first closes under the middle and under the far line of the channel from the high `first` to the highest close since, through `low`."""
    top, middle = low["at"], None
    for i in range(low["at"] + 1, len(closes)):
        if closes[i] < low["price"]:
            break
        if closes[i] > closes[top]:
            top = i
            continue
        if i < low["known"] or closes[top] <= first["price"]:
            continue
        slope = (closes[top] - first["price"]) / (top - first["at"])
        far = low["price"] + slope * (i - low["at"])
        if middle is None and closes[i] < far + (first["price"] + slope * (low["at"] - first["at"]) - low["price"]) / 2:
            middle = i
        if closes[i] < far:
            return middle, i
    return middle, None


def _correction_left(closes: Sequence[float], low: Sequence[float], pivots: Sequence[dict]) -> Iterator[tuple[int, int | None]]:
    """(the first close over the line through a rise's high and the lower high after it, the first later session that came back to that line and
    closed up), before the rise is given back or another high is known."""
    for k, (a, h, _, y) in enumerate(zip(pivots, pivots[1:], pivots[2:], pivots[3:])):
        if a["kind"] != "low" or pivots[k + 2]["price"] <= a["price"] or y["price"] >= h["price"]:
            continue
        slope = (y["price"] - h["price"]) / (y["at"] - h["at"])
        edge = lambda i: y["price"] + slope * (i - y["at"])  # noqa: E731,B023
        end = pivots[k + 5]["known"] if k + 5 < len(pivots) else len(closes)
        on = next((i for i in range(y["known"], end) if closes[i] > edge(i) or closes[i] <= a["price"]), None)
        if on is None or closes[on] <= a["price"]:
            continue
        back = None
        for i in range(on + 1, min(len(closes), on + BACK_WITHIN + 1)):
            if closes[i] < edge(i):
                break
            if i > on + 1 and low[i] <= edge(i) * (1 + TOUCH) and closes[i] > closes[i - 1]:
                back = i
                break
        yield on, back


def _counted_weeks(ends: Sequence[int], weekly: Sequence[float]) -> Iterator[int]:
    """The falling week right after a Fibonacci number of rising ones since a low, once that low is known and while no high is."""
    pivots = swings(list(weekly))["pivots"]
    for k, p in enumerate(pivots):
        if p["kind"] != "low":
            continue
        rose = 0
        for i in range(p["at"] + 1, pivots[k + 1]["known"] + 1 if k + 1 < len(pivots) else len(weekly)):
            if weekly[i] > weekly[i - 1]:
                rose += 1
            elif i >= p["known"] and rose in FIBONACCI and weekly[i - 1] > weekly[i - 2]:
                yield ends[i]


def mark_moments(closes: Sequence[float], low: Sequence[float], pivots: Sequence[dict], ends: Sequence[int], weekly: Sequence[float]) -> dict[str, list[int]]:
    """ends: the last session of each finished week, weekly: their closes. The channel of a correction uses the smaller turns of Bài 03."""
    dips = list(_dips(pivots))
    temporary = [_temporary(closes, high, bottom) for high, bottom in dips]
    left = list(_correction_left(closes, low, swings(list(closes), SMALL)["pivots"]))
    found = {name: [_reached(closes, high, bottom, times) for high, bottom in dips] for name, times in MARKS.items()} | {
        "ell_temp_mid": [m for m, _ in temporary], "ell_temp_edge": [e for _, e in temporary],
        "ell_corr_out": [on for on, _ in left], "ell_corr_back": [back for _, back in left],
        "ell_fib_week": list(_counted_weeks(ends, weekly))}
    return {k: sorted({i for i in v if i is not None}) for k, v in found.items()}
