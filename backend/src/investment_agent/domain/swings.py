"""Đỉnh, đáy theo Dow (DHE Bài 02, spec 2026-12-27): the highs and lows of a close series and the trend they make.

A high is known only from the first close `turn` under it, a low from the first close `turn` above it; "known" is that session, so nothing
is read before it could be. The trend at a session: "up" when the last high and the last low are both above the ones before, "down" when
both are under, "mixed" otherwise. A close already past the last high or low counts at once: a rise ends with the close under the last low.
Describes; measured on VN100 and VN-Index it did not tell what comes next (rule_checks)."""

from __future__ import annotations

TURN = 0.10  # owner, 27/12/2026


def swings(closes: list[float], turn: float = TURN) -> dict:
    pivots: list[dict] = []
    state: list[str | None] = []
    highs: list[float] = []
    lows: list[float] = []
    if not closes:
        return {"state": [], "pivots": []}
    way, top, low = 0, 0, 0  # way: 1 rising from a known low, -1 falling from a known high, 0 no turn yet; top, low: running extremes
    for i, c in enumerate(closes):
        if way >= 0 and c > closes[top]:
            top = i
        if way <= 0 and c < closes[low]:
            low = i
        if way >= 0 and c <= closes[top] * (1 - turn):
            pivots.append({"kind": "high", "at": top, "price": closes[top], "known": i})
            highs.append(closes[top])
            way, low = -1, i
        elif way <= 0 and c >= closes[low] * (1 + turn):
            pivots.append({"kind": "low", "at": low, "price": closes[low], "known": i})
            lows.append(closes[low])
            way, top = 1, i
        state.append(_trend(highs, lows, c))
    return {"state": state, "pivots": pivots}


def _trend(highs: list[float], lows: list[float], close: float) -> str | None:
    if len(highs) < 2 or len(lows) < 2:
        return None
    h1, h2 = (highs[-1], close) if close > highs[-1] else (highs[-2], highs[-1])
    l1, l2 = (lows[-1], close) if close < lows[-1] else (lows[-2], lows[-1])
    return "up" if h2 > h1 and l2 > l1 else "down" if h2 < h1 and l2 < l1 else "mixed"


def next_changes(closes: list[float], turn: float = TURN) -> dict:
    """The nearest price on each side at which the next close would change the state, and the state then; None when no price does.
    Tried on the levels where anything can change: the last high and low, and the two prices at which a turn becomes known."""
    now = swings(closes, turn)
    out: dict = {"below": None, "above": None}
    if not closes or now["state"][-1] is None:
        return out
    last, pivots = closes[-1], now["pivots"]
    levels = {next(p["price"] for p in reversed(pivots) if p["kind"] == kind) for kind in ("high", "low")}
    leg = closes[pivots[-1]["at"]:]
    levels.add(max(leg) * (1 - turn) if pivots[-1]["kind"] == "low" else min(leg) * (1 + turn))
    for side, way in (("below", -1), ("above", 1)):
        for level in sorted((v for v in levels if (v - last) * way >= 0), key=lambda v: abs(v - last)):
            state = swings([*closes, level * (1 + way * 1e-9)], turn)["state"][-1]
            if state != now["state"][-1]:
                out[side] = {"price": level, "state": state}
                break
    return out


def dip_now(closes: list[float]) -> dict | None:
    """The last known low under a high that no close has passed since (Elliott, Bài 05). given: the part of the rise before the high it gave back;
    gap_known, gap: the high against the close when the low became known, and now; sessions: since then. None when there is no such dip, while its low
    is not known, or when the whole rise was given back. Say how deep; what came of it was measured on tickers only."""
    pivots = swings(closes)["pivots"]
    if len(pivots) < 3 or pivots[-1]["kind"] != "low":
        return None
    start, top, low = pivots[-3:]
    known, high = low["known"], top["price"]
    if low["price"] <= start["price"] or max(closes[known:]) > high:
        return None
    return {"start": start, "top": top, "low": low, "given": (high - low["price"]) / (high - start["price"]),
            "gap_known": high / closes[known] - 1, "gap": high / closes[-1] - 1, "sessions": len(closes) - 1 - known}


def falling(closes: list[float], pivots: list[dict], i: int) -> dict | None:
    """The fall under way at session `i` (Elliott, Bài 06): the last turn known by then is a high after a known low. pivots: those known by then or
    more. low: the session of the lowest close since the high; given: the part of the rise given back so far; sessions, rose: how long the fall and the
    rise have lasted; confirm: the close that would make that low known; gone: the whole rise is given back. None in a rise."""
    known = [p for p in pivots if p["known"] <= i]
    if len(known) < 2 or known[-1]["kind"] != "high":
        return None
    start, top = known[-2:]
    low = min(range(top["at"], i + 1), key=closes.__getitem__)
    return {"start": start, "top": top, "low": low, "given": (top["price"] - closes[low]) / (top["price"] - start["price"]), "sessions": i - top["at"],
            "rose": top["at"] - start["at"], "confirm": closes[low] * (1 + TURN), "gone": closes[low] <= start["price"]}
