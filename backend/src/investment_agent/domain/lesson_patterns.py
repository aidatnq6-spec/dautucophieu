"""The reversal and continuation patterns of the advanced course's Bài 05 (spec 2026-12-28-nhip-giam-tu-dinh-design.md), from the known highs and lows of
domain.swings and closes alone. Each session is the first at which the pattern could be told; the two sides of a pattern exclude one another."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from .divergence import divergences
from .swings import TURN, swings

SAME = 0.03                 # two highs, or two lows, this near are one level
WAIT = 120                  # sessions a pattern may take to be settled after its last point is known


def _first(closes: Sequence[float], pivot: dict, up: Callable[[int], float], down: Callable[[int], float]) -> tuple[str, int] | None:
    for i in range(pivot["known"], min(len(closes), pivot["known"] + WAIT)):
        if closes[i] > up(i):
            return "up", i
        if closes[i] < down(i):
            return "down", i
    return None


def doubles(closes: Sequence[float], pivots: Sequence[dict]) -> list[dict]:
    """Two highs (kind "high") or two lows next to each other on one level, and the first close past the level or past the turn between them."""
    out = []
    for a, mid, b in zip(pivots, pivots[1:], pivots[2:]):
        if abs(b["price"] / a["price"] - 1) > SAME:
            continue
        high = a["kind"] == "high"
        level = (max if high else min)(a["price"], b["price"])
        top, base = (level, mid["price"]) if high else (mid["price"], level)
        if found := _first(closes, b, lambda i: top, lambda i: base):  # noqa: B023
            out.append({"kind": a["kind"], "way": found[0], "on": found[1], "level": level, "first": a["at"], "second": b["at"]})
    return out


HEAD, SHOULDERS = 0.03, 0.10    # the middle high stands this far over both shoulders; the shoulders are this near each other
RISEN, SMALL = 0.20, 0.05       # an early confirm is told after a rise this large, at the last low of turns this small
WAVE_TWO = (0.5, 0.618)         # the part of the first rise the second leg gives back


def formed(pivots: Sequence[dict]) -> list[dict]:
    """Every shape of heads(), settled or not."""
    out = []
    for a, x, head, y, b in zip(pivots, pivots[1:], pivots[2:], pivots[3:], pivots[4:]):
        sign = 1 if a["kind"] == "high" else -1
        if abs(b["price"] / a["price"] - 1) <= SHOULDERS and all(sign * (head["price"] / s["price"] - 1) >= HEAD for s in (a, b)):
            out.append({"kind": a["kind"], "left": a["at"], "head": head["at"], "right": b, "x": x, "y": y})
    return out


def neck_at(p: dict, i: int) -> float:
    """The line through the two turns, carried on to session i."""
    x, y = p["x"], p["y"]
    return y["price"] + (y["price"] - x["price"]) / (y["at"] - x["at"]) * (i - y["at"])


def heads(closes: Sequence[float], pivots: Sequence[dict]) -> list[dict]:
    """Head and shoulders at a top (kind "high") or upside down ("low"): the first close past the line through its two turns, or past the right shoulder.
    left, head: the sessions of the left shoulder and of the head; right: the right shoulder; x, y: the two turns."""
    out = []
    for p in formed(pivots):
        neck, edge = lambda i: neck_at(p, i), lambda i: p["right"]["price"]  # noqa: E731,B023
        if found := _first(closes, p["right"], *((edge, neck) if p["kind"] == "high" else (neck, edge))):
            out.append({**p, "way": found[0], "on": found[1]})
    return out


def shoulders(closes: Sequence[float], pivots: Sequence[dict]) -> list[tuple[str, str, int]]:
    return [(h["kind"], h["way"], h["on"]) for h in heads(closes, pivots)]


def triangles(closes: Sequence[float], pivots: Sequence[dict]) -> list[tuple[str, int]]:
    """Four turns that close in, a lower high and a higher low, and the first close past the last high or the last low."""
    out = []
    for q in zip(pivots, pivots[1:], pivots[2:], pivots[3:]):
        (h1, h2), (l1, l2) = ([p["price"] for p in q if p["kind"] == kind] for kind in ("high", "low"))
        if h2 < h1 and l2 > l1 and (found := _first(closes, q[-1], lambda i: h2, lambda i: l2)):  # noqa: B023
            out.append(found)
    return out


def early_lost(closes: Sequence[float], pivots: Sequence[dict]) -> list[int]:
    """Once in each rise of RISEN from a known low: the first close under the newest low of the smaller turns, told by what was known that day."""
    small, out = [p for p in swings(list(closes), SMALL)["pivots"] if p["kind"] == "low"], []
    for low in (p for p in pivots if p["kind"] == "low"):
        top, inner = low["price"], None
        seen = [p for p in small if p["at"] > low["at"]]
        for i in range(low["at"] + 1, len(closes)):
            if closes[i] < low["price"] or (i > low["known"] and closes[i] <= top * (1 - TURN)):
                break
            top = max(top, closes[i])
            while seen and seen[0]["known"] < i:
                inner = seen.pop(0)
            if inner and i >= low["known"] and top >= low["price"] * (1 + RISEN) and closes[i] < inner["price"]:
                out.append(i)
                break
    return out


def second_waves(pivots: Sequence[dict]) -> list[int]:
    """In a fall, a first rise that stays under the high before it, then a low that gives back half to 0,618 of it: the session that low is known."""
    return [z["known"] for before, low, high, z in zip(pivots, pivots[1:], pivots[2:], pivots[3:])
            if z["kind"] == "low" and before["price"] > high["price"] and WAVE_TWO[0] <= (high["price"] - z["price"]) / (high["price"] - low["price"]) <= WAVE_TWO[1]]


def thirds(found: Sequence[dict]) -> list[int]:
    """found: of domain.divergence. Three rising highs with RSI lower each time: two pairs that share the middle high."""
    return [z["known"] for a, z in zip(found, found[1:]) if a["at"][1] == z["at"][0]]


def pattern_moments(closes: Sequence[float], pivots: Sequence[dict], strength: Sequence[float | None]) -> dict[str, list[int]]:
    out: dict[str, set[int]] = {k: set() for k in ("double_high_lost", "double_high_passed", "double_low_lost", "double_low_passed", "shoulders_lost", "shoulders_passed",
                                                    "triangle_up", "triangle_down")}
    for d in doubles(closes, pivots):
        out[f"double_{d['kind']}_{'passed' if d['way'] == 'up' else 'lost'}"].add(d["on"])
    for kind, way, i in shoulders(closes, pivots):
        if (kind, way) in (("high", "down"), ("low", "up")):
            out["shoulders_lost" if kind == "high" else "shoulders_passed"].add(i)
    for way, i in triangles(closes, pivots):
        out[f"triangle_{way}"].add(i)
    return {k: sorted(v) for k, v in out.items()} | {"early_lost": early_lost(closes, pivots), "second_wave": second_waves(pivots), "rsi_third": thirds(divergences(closes, strength, pivots))}
