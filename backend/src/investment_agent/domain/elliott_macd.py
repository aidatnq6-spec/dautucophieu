"""Sóng Elliott, Bài 12 (spec 2026-12-28-song-elliott-design.md): what the lesson adds on MACD and Stochastic to the rules already measured. Events only,
each known on its day; they are measured, not followed."""

from __future__ import annotations

from collections.abc import Sequence

from investment_agent.market.indicators import macd

from .elliott import SMALL
from .lesson_intensity import stochastic
from .swings import swings

BESIDE = 3                  # sessions each side of a turn in which its histogram is read
LOW, HIGH = 20, 80          # the lesson's two marks of Stochastic


def crosses_down(line: Sequence[float | None], signal: Sequence[float | None]) -> list[int]:
    """The sessions MACD passes under its signal while it is under zero."""
    return [i for i in range(1, len(line)) if None not in (signal[i - 1], signal[i]) and line[i - 1] >= signal[i - 1] and line[i] < signal[i] and line[i] < 0]


def tired(state: Sequence[str | None], line: Sequence[float | None], signal: Sequence[float | None]) -> list[bool]:
    """Whether highs and lows still rise while MACD is under its signal and fell on this session and the one before."""
    return [i >= 2 and way == "up" and signal[i] is not None and line[i - 2] is not None and line[i] < signal[i] and line[i] < line[i - 1] < line[i - 2]
            for i, way in enumerate(state)]


def starts(held: Sequence[bool]) -> list[int]:
    return [i for i, now in enumerate(held) if now and not (i and held[i - 1])]


def tired_since(closes: Sequence[float]) -> int | None:
    """The first session of the tiredness still there on the last one, or None."""
    held = tired(swings(list(closes), SMALL)["state"], *macd(list(closes)))
    return starts(held)[-1] if held and held[-1] else None


def histogram_pairs(closes: Sequence[float], bars: Sequence[float | None], pivots: Sequence[dict]) -> dict[str, list[int]]:
    """Two lows, or two highs, in a row against the histogram's furthest bar beside each, as a share of the price; a turn whose bars are all on the
    other side of zero is not read. Each is told the day the later turn is known."""
    out: dict[str, list[int]] = {"ell_sling_up": [], "ell_sling_down": [], "ell_hist_low": []}
    for a, z in zip(pivots, pivots[2:]):
        sign = 1 if z["kind"] == "low" else -1

        def furthest(p: dict) -> float:
            near = [sign * v for v in bars[max(0, p["at"] - BESIDE):min(z["known"], p["at"] + BESIDE) + 1] if v is not None]
            return min(near, default=0.0) / closes[p["at"]]
        first, last = furthest(a), furthest(z)
        if first >= 0 or last >= 0:
            continue
        if sign * (z["price"] - a["price"]) > 0 and last < first:
            out["ell_sling_up" if sign > 0 else "ell_sling_down"].append(z["known"])
        elif sign > 0 and z["price"] <= a["price"] and last > first:
            out["ell_hist_low"].append(z["known"])
    return out


def oscillator_moments(closes: Sequence[float], high: Sequence[float], low: Sequence[float]) -> dict[str, list[int]]:
    """Turns of SMALL; "sideways" is a trend that is neither up nor down."""
    line, signal = macd(list(closes))
    found, place = swings(list(closes), SMALL), stochastic(high, low, closes)
    bars = [None if s is None else a - s for a, s in zip(line, signal)]
    level = [i for i in range(1, len(closes)) if found["state"][i] == "mixed" and place[i - 1] is not None]
    return {"ell_macd_lost": crosses_down(line, signal), "ell_macd_tired": starts(tired(found["state"], line, signal)), **histogram_pairs(closes, bars, found["pivots"]),
            "ell_sto_low": [i for i in level if place[i] <= LOW < place[i - 1]], "ell_sto_high": [i for i in level if place[i] >= HIGH > place[i - 1]]}
