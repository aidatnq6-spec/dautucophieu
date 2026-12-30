"""Sóng Elliott, Bài 01 to 07 (spec 2026-12-28-song-elliott-design.md): the waves of the lesson that the known highs and lows of domain.swings can tell.

No count is chosen: one turn size, and a count starts only at a low under the low before it. Another size gives another count, so nothing here says
which wave the price is in; it names moments, each known on its day."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from .swings import falling, swings

FRESH = 20                  # sessions after the first wave's high was passed that it still counts as just passed
DEEP = 0.7                  # the lesson: the second wave usually gives back 70% to 90% of the first


def leg_volume(volume: Sequence[float], a: dict, z: dict) -> float:
    """Average volume of the sessions after the turn `a` to the turn `z`."""
    part = volume[a["at"] + 1:z["at"] + 1]
    return sum(part) / len(part) if part else 0.0


def _starts(pivots: Sequence[dict]) -> Iterator[int]:
    """Where a count can start: a low under the low before it."""
    return (k for k in range(2, len(pivots)) if pivots[k]["kind"] == "low" and pivots[k]["price"] < pivots[k - 2]["price"])


def first_waves(closes: Sequence[float], pivots: Sequence[dict]) -> list[dict]:
    """A new low, a high and a higher low. passed: the first close over that high; lost: the first under the higher low; both None while neither
    came. The wait ends when the next low is known. given: the part of the first wave the second gave back; before: the high the fall to the start
    came from; regained: the part of that fall the first wave took back, balanced from 1 (Bài 21)."""
    out = []
    for k in _starts(pivots):
        if k + 2 >= len(pivots) or pivots[k + 2]["price"] <= pivots[k]["price"]:
            continue
        before, start, top, low = pivots[k - 1:k + 3]
        end = pivots[k + 4]["known"] if k + 4 < len(pivots) else len(closes)
        on = next((i for i in range(low["known"], end) if closes[i] > top["price"] or closes[i] < low["price"]), None)
        rose = on is not None and closes[on] > top["price"]
        out.append({"before": before, "regained": (top["price"] - start["price"]) / (before["price"] - start["price"]), "start": start, "top": top, "low": low, "passed": on if rose else None, "lost": None if rose else on, "over": k + 4 < len(pivots) and on is None,
                    "given": (top["price"] - low["price"]) / (top["price"] - start["price"])})
    return out


def wave_now(closes: Sequence[float]) -> dict | None:
    """The first wave whose high a close is still waited for, or was passed within FRESH sessions; sessions: since that close; fell: closed under the
    second wave's low since. None when there is neither."""
    for w in reversed(first_waves(closes, swings(list(closes))["pivots"])):
        if w["passed"] is None:
            if w["lost"] is None and not w["over"]:
                return {**w, "state": "waiting", "sessions": None, "fell": False}
        elif (ago := len(closes) - 1 - w["passed"]) <= FRESH:
            return {**w, "state": "passed", "sessions": ago, "fell": min(closes[w["passed"]:]) < w["low"]["price"]}
    return None


def broken_rules(prices: Sequence[float]) -> list[str]:
    """Which of the three classical rules the turns 0 to 4 or 5 of a rising count break: second, third, fourth. The third is judged once there is a fifth."""
    p = list(prices)
    out = ["second"] if len(p) > 2 and p[2] <= p[0] else []
    if len(p) > 5 and p[3] - p[2] < min(p[1] - p[0], p[5] - p[4]):
        out.append("third")
    if len(p) > 4 and p[4] <= p[1]:
        out.append("fourth")
    return out


def _rising(q: Sequence[dict]) -> bool:
    return all(z["price"] > a["price"] for a, z in zip(q, q[2:]))


def five_waves(pivots: Sequence[dict]) -> list[Sequence[dict]]:
    """The six turns of five waves rising from a new low, with the three rules kept."""
    legs = (pivots[k:k + 6] for k in _starts(pivots) if k + 5 < len(pivots))
    return [q for q in legs if _rising(q) and not broken_rules([p["price"] for p in q])]


def _fifths(closes: Sequence[float], pivots: Sequence[dict]) -> list[tuple[Sequence[dict], int]]:
    """The turns 0 to 4 and the first close over the third wave's high after a fourth that keeps the rules, unless its low is lost first."""
    out = []
    for k in _starts(pivots):
        q = pivots[k:k + 5]
        if len(q) == 5 and _rising(q) and not broken_rules([p["price"] for p in q]):
            on = next((i for i in range(q[4]["known"], len(closes)) if closes[i] > q[3]["price"] or closes[i] < q[4]["price"]), None)
            if on is not None and closes[on] > q[3]["price"]:
                out.append((q, on))
    return out


def _thirds(pivots: Sequence[dict], sign: int) -> list[int]:
    """When a third high and a third low in a row became known, each past the one before."""
    out, was = [], False
    for j, p in enumerate(pivots):
        last = pivots[max(0, j - 5):j + 1]
        now = len(last) == 6 and all(sign * (z["price"] - a["price"]) > 0 for a, z in zip(last, last[2:]))
        if now and not was:
            out.append(p["known"])
        was = now
    return out


def elliott_moments(closes: Sequence[float], volume: Sequence[float], pivots: Sequence[dict]) -> dict[str, list[int]]:
    passed = [w for w in first_waves(closes, pivots) if w["passed"] is not None]
    fives = five_waves(pivots)
    quiet = lambda a, b, c, d: leg_volume(volume, c, d) < leg_volume(volume, a, b)  # noqa: E731  the leg c-d on less volume than a-b
    bounces = [(a, b, c) for a, b, c in zip(pivots, pivots[1:], pivots[2:]) if c["kind"] == "high" and c["price"] < a["price"]]
    found = {
        "ell_wave3": [w["passed"] for w in passed],
        "ell_wave3_deep": [w["passed"] for w in passed if w["given"] >= DEEP],
        "ell_wave3_quiet": [w["passed"] for w in passed if quiet(w["start"], w["top"], w["top"], w["low"])],
        "ell_even": [w["passed"] for w in passed if w["regained"] >= 1], "ell_uneven": [w["passed"] for w in passed if w["regained"] < 1],
        "ell_third_up": _thirds(pivots, 1), "ell_third_down": _thirds(pivots, -1),
        "ell_wave5": [on for _, on in _fifths(closes, pivots)],
        "ell_five": [q[5]["known"] for q in fives],
        "ell_five_quiet": [q[5]["known"] for q in fives if quiet(q[2], q[3], q[4], q[5])],
        "ell_bounce_quiet": [c["known"] for a, b, c in bounces if quiet(a, b, b, c)],
    }
    return {k: sorted(set(v)) for k, v in found.items()}


def _diagonals(pivots: Sequence[dict]) -> Iterator[tuple[Sequence[dict], int, bool]]:
    """(the six turns, 1 rising or -1 falling, whether narrowing) of every five waves whose fourth enters the first while the waves 1, 3, 5 shrink or
    grow (Bài 02). A diagonal may stand at a trend's end, so its start needs no new low."""
    for k in range(len(pivots) - 5):
        q = pivots[k:k + 6]
        sign = 1 if q[0]["kind"] == "low" else -1
        p = [sign * x["price"] for x in q]
        one, three, five = p[1] - p[0], p[3] - p[2], p[5] - p[4]
        if all(z > a for a, z in zip(p, p[2:])) and p[4] <= p[1] and (one > three > five or one < three < five):
            yield q, sign, one > three


def _line_lost(closes: Sequence[float], q: Sequence[dict]) -> int | None:
    """The first close under the line through the turns 2 and 4 of a rising diagonal once its fifth is known, unless a new high comes first."""
    slope = (q[4]["price"] - q[2]["price"]) / (q[4]["at"] - q[2]["at"])
    for i in range(q[5]["known"], len(closes)):
        if closes[i] > q[5]["price"]:
            return None
        if closes[i] < q[4]["price"] + slope * (i - q[4]["at"]):
            return i
    return None


def diagonal_moments(closes: Sequence[float], pivots: Sequence[dict]) -> dict[str, list[int]]:
    found = list(_diagonals(pivots))
    rising = [(q, narrow) for q, sign, narrow in found if sign > 0]
    lost = [_line_lost(closes, q) for q, _ in rising]
    out = {
        "ell_diag": [q[5]["known"] for q, _ in rising],
        "ell_diag_narrow": [q[5]["known"] for q, narrow in rising if narrow],
        "ell_diag_wide": [q[5]["known"] for q, narrow in rising if not narrow],
        "ell_diag_line": [i for i in lost if i is not None],
        "ell_diag_fall": [q[5]["known"] for q, sign, _ in found if sign < 0],
    }
    return {k: sorted(set(v)) for k, v in out.items()}


SMALL = 0.05                # corrections are smaller than the waves they are in: turns of this size (as lesson_patterns.SMALL)
FLAT_B, ZIGZAG_B, SAME_C, LONG_C = 0.9, 0.8, 0.25, 2.618    # the limits of the web's lib/correction-count.ts: the lesson gives words only


def _correction(start: float, top: float, a: float, b: float, c: float) -> str | None:
    """The rule of a correction A-B-C in the rise start-top, by prices alone; None when it is none of the four told, or the rise was given back."""
    if min(a, c) <= start:
        return None
    first = top - a
    back, last = (b - a) / first, (b - c) / first
    if back < ZIGZAG_B:
        return "ell_zigzag" if c < a else None
    if back < FLAT_B or last >= LONG_C:
        return None
    if back > 1:
        return "ell_flat_wide" if c < a else "ell_flat_run"
    return "ell_flat" if abs(last - 1) <= SAME_C else None


def _triangle_entries(closes: Sequence[float], q: Sequence[dict]) -> tuple[int | None, int | None]:
    """The first close over the line through the highs B and D of a narrowing triangle, and the first over D, before one under C or under the line A-C."""
    _, a, b, c, d = q
    upper, lower = ((z["price"] - y["price"]) / (z["at"] - y["at"]) for y, z in ((b, d), (a, c)))
    on = None
    for i in range(d["known"], len(closes)):
        edge, floor = d["price"] + upper * (i - d["at"]), c["price"] + lower * (i - c["at"])
        if (on is None and edge <= floor) or closes[i] < min(floor, c["price"]):
            break
        if on is None and closes[i] > edge:
            on = i
        if closes[i] > d["price"]:
            return on, i
    return on, None


def correction_moments(closes: Sequence[float]) -> dict[str, list[int]]:
    """Bài 03: the corrections of a rise once their last low is known, and the two entries of a narrowing triangle. The triangle asks for no rise
    before it: with one there were six in ten years."""
    pivots = swings(list(closes), SMALL)["pivots"]
    out: dict[str, set[int]] = {k: set() for k in ("ell_flat", "ell_flat_run", "ell_flat_wide", "ell_zigzag", "ell_tri_line", "ell_tri_top")}
    for q in zip(pivots, pivots[1:], pivots[2:], pivots[3:], pivots[4:]):
        p = [x["price"] for x in q]
        if q[0]["kind"] == "low":
            if name := _correction(*p):
                out[name].add(q[4]["known"])
        elif p[4] < p[2] < p[0] and p[3] > p[1]:
            for name, i in zip(("ell_tri_line", "ell_tri_top"), _triangle_entries(closes, q)):
                if i is not None:
                    out[name].add(i)
    return {k: sorted(v) for k, v in out.items()}


TIME, SHORTEST = 1.618, 3    # the lesson's length of the wave Y in sessions: 1,618 x W - X; under 3 sessions it says nothing
LATE, USUAL, DRY = 5, 50, 0.8    # sessions, and the share of the usual volume under which a triangle's end counts as dried up


def _joined(p: Sequence[float]) -> bool:
    """Nine turns: a rise, the correction W, the wave X up, the correction Y, both flats or zigzags of _correction, the rise never given back."""
    return min(p[2:]) > p[0] and _correction(*p[:5]) is not None and _correction(p[0], *p[5:]) is not None


def _timed(pivots: Sequence[dict], n: int) -> Iterator[int]:
    """The session TIME x W - X after the end of X, once that end is known and while the low of Y is not."""
    for k, (a, w, x) in enumerate(zip(pivots, pivots[1:], pivots[2:])):
        length = TIME * (w["at"] - a["at"]) - (x["at"] - w["at"])
        if a["kind"] == "high" and x["price"] < a["price"] and length >= SHORTEST:
            i = x["at"] + round(length)
            if x["known"] <= i < (pivots[k + 3]["known"] if k + 3 < len(pivots) else n):
                yield i


def _start_lost(closes: Sequence[float], q: Sequence[dict], sign: int) -> int | None:
    """The first close past the start of five waves that keep the three rules, unless one past their end comes first. sign: 1 rising, -1 falling."""
    p = [sign * x["price"] for x in q]
    if not all(z > a for a, z in zip(p, p[2:])) or broken_rules(p):
        return None
    on = next((i for i in range(q[5]["known"], len(closes)) if sign * closes[i] > p[5] or sign * closes[i] < p[0]), None)
    return on if on is not None and sign * closes[on] < p[0] else None


def _dried(volume: Sequence[float], on: int) -> bool:
    return on >= USUAL and sum(volume[on - LATE:on]) / LATE < DRY * sum(volume[on - USUAL:on]) / USUAL


def complex_moments(closes: Sequence[float], volume: Sequence[float]) -> dict[str, list[int]]:
    """Bài 04: a double correction, the length of its last wave, a triangle left on little volume, five waves that lose their start."""
    pivots = swings(list(closes), SMALL)["pivots"]
    out: dict[str, set[int]] = {k: set() for k in ("ell_wxy", "ell_time", "ell_tri_dry", "ell_five_lost", "ell_fall_lost")}
    out["ell_time"].update(_timed(pivots, len(closes)))
    for k, first in enumerate(pivots):
        q = pivots[k:k + 9]
        p = [x["price"] for x in q]
        if len(q) == 9 and first["kind"] == "low" and _joined(p):
            out["ell_wxy"].add(q[8]["known"])
        if len(q) >= 5 and first["kind"] == "high" and p[4] < p[2] < p[0] and p[3] > p[1]:
            on, _ = _triangle_entries(closes, q[:5])
            if on is not None and _dried(volume, on):
                out["ell_tri_dry"].add(on)
        if len(q) >= 6:
            name, sign = ("ell_five_lost", 1) if first["kind"] == "low" else ("ell_fall_lost", -1)
            if (on := _start_lost(closes, q[:6], sign)) is not None:
                out[name].add(on)
    return {k: sorted(v) for k, v in out.items()}


def dip_moments(closes: Sequence[float], pivots: Sequence[dict], grid: Sequence[int]) -> dict[str, list[int]]:
    """Bài 06: a correction needs time against the wave before it. ell_dip_long: at the sessions of `grid`, a fall under way that has lasted at least as
    long as the rise before it; ell_dip_done: such a dip once its low is known. Neither once the whole rise is given back."""
    now = ((i, falling(closes, pivots, i)) for i in grid)
    done = [low["known"] for a, top, low in zip(pivots, pivots[1:], pivots[2:])
            if low["kind"] == "low" and low["price"] > a["price"] and low["at"] - top["at"] >= top["at"] - a["at"]]
    return {"ell_dip_long": [i for i, d in now if d and not d["gone"] and d["sessions"] >= d["rose"]], "ell_dip_done": done}


SPAN, MOVED, FEW, THIN = 20, 0.10, 6, 0.6    # Bài 07 gives words only: over 20 sessions a move from 10%, at most 6 sessions against it, each on average 60% of the others
LOUD = 1.5                                  # of the average volume of the 20 sessions before


def _few_against(closes: Sequence[float], i: int, sign: int) -> bool:
    """Whether the SPAN sessions to `i` moved far one way (sign 1 up, -1 down) with few and small sessions against it."""
    if i < SPAN or sign * (closes[i] / closes[i - SPAN] - 1) < MOVED:
        return False
    moves = [sign * (closes[j] / closes[j - 1] - 1) for j in range(i - SPAN + 1, i + 1)]
    along, against = [v for v in moves if v > 0], [-v for v in moves if v < 0]
    return not against or (len(against) <= FEW and sum(against) / len(against) <= THIN * sum(along) / len(along))


def _channel_break(closes: Sequence[float], pivots: Sequence[dict], w: dict) -> int | None:
    """The first close over the line through the first wave's high along points 0 and 2, before the next high is known or the second wave's low is lost."""
    start, top, low = w["start"], w["top"], w["low"]
    slope = (low["price"] - start["price"]) / (low["at"] - start["at"])
    end = next((p["known"] for p in pivots if p["known"] > low["known"] and p["kind"] == "high"), len(closes))
    on = next((i for i in range(low["known"], end) if closes[i] < low["price"] or closes[i] > top["price"] + slope * (i - top["at"])), None)
    return on if on is not None and closes[on] >= low["price"] else None


def extension_moments(closes: Sequence[float], volume: Sequence[float], pivots: Sequence[dict], grid: Sequence[int]) -> dict[str, list[int]]:
    """Bài 07, the signs of an extended wave: few and small sessions against a move (read at the sessions of `grid`), the channel 0-2 left on large
    volume, the third wave's high passed on more volume than any session of the third wave had."""
    channel = {_channel_break(closes, pivots, w) for w in first_waves(closes, pivots)} - {None}
    return {"ell_few_down": [i for i in grid if _few_against(closes, i, 1)], "ell_few_up": [i for i in grid if _few_against(closes, i, -1)],
            "ell_channel_loud": sorted(i for i in channel if i >= SPAN and volume[i] >= LOUD * sum(volume[i - SPAN:i]) / SPAN),
            "ell_wave5_loud": sorted({on for q, on in _fifths(closes, pivots) if volume[on] > max(volume[q[2]["at"] + 1:q[3]["at"] + 1])})}
