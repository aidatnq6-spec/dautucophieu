"""Thử lại đáy (DHE Bài 08, Wyckoff's phases A to D; spec 2026-12-27-thu-lai-day-design.md): a deep fall to a low, a rebound to a high, a return to
about the same low on much less volume, then the close that passes the rebound's high or loses the tested low.

The lows and highs are those of domain.swings, so a test is told only once the price has turned 10% up from it. Describes, never recommends."""

from __future__ import annotations

from collections.abc import Sequence

FELL, FROM = 0.20, 120  # the first low stands this far under the highest close of the FROM sessions before it
NEAR = 0.07             # the tested low is within this of the first one, above or below
QUIET = 0.7             # its volume against the first low's
AROUND = 5              # sessions taken on each side of a low for its volume
WAIT = 120              # sessions a passing close is waited for


def setups(closes: Sequence[float], pivots: Sequence[dict]) -> list[dict]:
    """low, top, test: the pivots; out: the session that ended it, None while it is waited for; how: "passed", "lost", "expired" or None."""
    found = []
    for low, top, test in zip(pivots, pivots[1:], pivots[2:]):
        if test["kind"] != "low" or abs(test["price"] / low["price"] - 1) > NEAR or low["price"] / max(closes[max(0, low["at"] - FROM):low["at"] + 1]) - 1 > -FELL:
            continue
        out = how = None
        for i in range(test["known"], min(len(closes), test["known"] + WAIT)):
            if closes[i] < test["price"] or closes[i] > top["price"]:
                out, how = i, "lost" if closes[i] < test["price"] else "passed"
                break
        if out is None and len(closes) >= test["known"] + WAIT:
            out, how = test["known"] + WAIT - 1, "expired"
        found.append({"low": low, "top": top, "test": test, "out": out, "how": how})
    return found


def volume_share(volume: Sequence[float | None], low_at: int, test_at: int, until: int) -> float | None:
    """The mean volume around the tested low over that around the first one, nothing after `until` read. None when a session's volume is missing."""
    def mean(at):
        part = volume[max(0, at - AROUND):min(at + AROUND, until + 1)]
        return sum(part) / len(part) if part and all(v is not None for v in part) else None
    first, second = mean(low_at), mean(test_at)
    return second / first if first and second is not None else None
