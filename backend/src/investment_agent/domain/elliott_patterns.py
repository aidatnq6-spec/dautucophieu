"""Sóng Elliott, Bài 18 (spec 2026-12-28-song-elliott-design.md): the lesson's "bổ trợ" not measured before. Double fail swings by day and by week, three highs or
lows on one level, and the second entry, after the neckline has been tried again. Measured only; never a reminder to buy or sell."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from .lesson_patterns import SAME, WAIT, formed, heads, neck_at
from .swings import swings

NEAR = 0.01  # a close this near the neckline, or past it, has tried it again
BACK = 20    # sessions it may take to try the line, and then to leave it


def fail_swings(opens: Sequence[float], high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> tuple[list[int], list[int]]:
    """(turns up, turns down): two green candles with rising highs, then a close under the second one's low; and the same upside down."""
    ups, downs = [], []
    for k in range(2, len(close)):
        a, b = k - 2, k - 1
        if close[a] > opens[a] and close[b] > opens[b] and high[b] > high[a] and close[k] < low[b]:
            downs.append(k)
        elif close[a] < opens[a] and close[b] < opens[b] and low[b] < low[a] and close[k] > high[b]:
            ups.append(k)
    return ups, downs


def three_levels(closes: Sequence[float], pivots: Sequence[dict]) -> dict[str, list[int]]:
    """Three highs (lows) in a row on one level, told at the first close past the farther of the two turns between them, unless the level went first."""
    out: dict[str, list[int]] = {"high": [], "low": []}
    for q in zip(pivots, pivots[1:], pivots[2:], pivots[3:], pivots[4:]):
        prices, turns, known = [p["price"] for p in q[::2]], [p["price"] for p in q[1::2]], q[4]["known"]
        if max(prices) / min(prices) - 1 > SAME:
            continue
        top, base = (max(prices), min(turns)) if q[0]["kind"] == "high" else (max(turns), min(prices))
        on = next((i for i in range(known, min(len(closes), known + WAIT)) if not base <= closes[i] <= top), None)
        if on is not None and (closes[on] < base) == (q[0]["kind"] == "high"):
            out[q[0]["kind"]].append(on)
    return out


def again(closes: Sequence[float], p: dict) -> int | None:
    """p: of heads(), its neckline passed at p["on"]. The first close back on the far side, moving away, after a close has tried the line."""
    side = 1 if p["kind"] == "high" else -1
    past = lambda i, near=0.0: side * (closes[i] - neck_at(p, i) * (1 - near * side))  # noqa: E731
    span = lambda i: range(i + 1, min(len(closes), i + 1 + BACK))  # noqa: E731
    tried = next((i for i in span(p["on"]) if past(i, NEAR) >= 0), None)
    return None if tried is None else next((i for i in span(tried) if side * (closes[i] - closes[i - 1]) < 0 and past(i) < 0), None)


def beyond(closes: Sequence[float], p: dict) -> int | None:
    """p: of heads(), its neckline passed at p["on"]. Bài 23's second entry: the first close, from that session on, past the turn beside the right shoulder;
    None when a close goes back past the right shoulder first or it takes over WAIT sessions."""
    side = 1 if p["kind"] == "high" else -1
    for i in range(p["on"], min(len(closes), p["on"] + WAIT + 1)):
        if side * (closes[i] - p["right"]["price"]) > 0:
            return None
        if side * (closes[i] - p["y"]["price"]) < 0:
            return i
    return None


def neck_now(rows: Sequence[tuple[date, float, float, float, float]]) -> dict | None:
    """rows: (day, open, high, low, close) of finished sessions, oldest first. The newest head and shoulders (kind "high") or its reverse ("low") whose right
    shoulder is known: "waiting", with the neckline at the last session, or settled within BACK sessions, "passed" (the neckline) or "failed" (the right
    shoulder), with the neckline that day. sessions: since the shoulder was known, or since it was settled. None when there is none."""
    closes, last = [r[4] for r in rows], len(rows) - 1
    pivots = swings(closes)["pivots"]
    ended = {(p["left"], p["head"]): p for p in heads(closes, pivots)}
    for p in reversed(formed(pivots)):
        end = ended.get((p["left"], p["head"]))
        since = end["on"] if end else p["right"]["known"]
        if last - since >= (BACK if end else WAIT):
            continue
        state = "waiting" if end is None else "passed" if (end["way"] == "down") == (p["kind"] == "high") else "failed"
        return {"kind": p["kind"], "state": state, "left": rows[p["left"]][0].isoformat(), "head": rows[p["head"]][0].isoformat(), "right": rows[p["right"]["at"]][0].isoformat(),
                "neck": round(neck_at(p, since if end else last), 2), "edge": p["right"]["price"], "on": rows[since][0].isoformat() if end else None, "sessions": last - since}
    return None


def pattern_rules(closes: Sequence[float], pivots: Sequence[dict], day: dict, ends: Sequence[int], week: dict) -> dict[str, list[int]]:
    """day, week: {"open", "high", "low", "close"}, "open" None when it is not kept, and then no candle is read; ends: the last session of each finished week."""
    parts = lambda b: fail_swings(b["open"], b["high"], b["low"], b["close"]) if b["open"] else ([], [])  # noqa: E731
    (up, down), (week_up, week_down), three = parts(day), parts(week), three_levels(closes, pivots)
    passed = [p for p in heads(closes, pivots) if (p["kind"], p["way"]) in (("high", "down"), ("low", "up"))]
    lost, second = ({kind: sorted({k for p in passed if p["kind"] == kind and (k := entry(closes, p)) is not None}) for kind in ("high", "low")} for entry in (again, beyond))
    return {"ell_fail_up": up, "ell_fail_down": down, "ell_fail_week_up": [ends[k] for k in week_up], "ell_fail_week_down": [ends[k] for k in week_down],
            "ell_three_highs": three["high"], "ell_three_lows": three["low"], "ell_neck_down": lost["high"], "ell_neck_up": lost["low"],
            "ell_shoulder_down": second["high"], "ell_shoulder_up": second["low"]}
