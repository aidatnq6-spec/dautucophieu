"""Dư địa giá trước khi mua (DHE Bài 05, spec 2026-12-27-du-dia-gia-design.md): the nearest old high over the price, the nearest old low under it,
and the room between them. The lesson leaves a stock alone when that room is under 15%, and calls the ground right at a level dangerous."""

from decimal import ROUND_HALF_UP, Decimal

from .swings import swings

TURNS = 12       # the newest highs and lows looked at
NARROW = 0.15    # room under this is narrow
CLOSE_BY = 0.03  # this near over the old low is "right at" it


def levels_around(pivots: list[dict], close: float) -> tuple[dict | None, dict | None]:
    """The nearest high over the close and the nearest low under it, among the TURNS newest turns."""
    recent = pivots[-TURNS:]
    return (min((p for p in recent if p["kind"] == "high" and p["price"] > close), key=lambda p: p["price"], default=None),
            max((p for p in recent if p["kind"] == "low" and p["price"] < close), key=lambda p: p["price"], default=None))


WAVE = 0.20      # a rise before the correction smaller than this gives no target


def wave_target(closes: list[float], pivots: list[dict]) -> float | None:
    """The lesson's second target (DHE Bài 06): the newest known high's rise from the low before it, laid on the lowest close since that high.
    None when that rise was small, when the fall has undone it, or when the price is already there."""
    k = next((i for i in range(len(pivots) - 1, 0, -1) if pivots[i]["kind"] == "high"), None)
    if k is None:
        return None
    top, start = pivots[k], pivots[k - 1]["price"]
    low = min(closes[top["at"]:])
    target = low + top["price"] - start
    return target if top["price"] / start - 1 >= WAVE and low > start and target > closes[-1] else None


LOW_BACK = 60    # sessions the newest low is looked for in, today's close included (DHE Bài 07)


def recent_low(closes: list[tuple[str, float]]) -> dict | None:
    """The lowest close of the last LOW_BACK sessions and how far over it the last close is. None with fewer sessions."""
    if len(closes) < LOW_BACK:
        return None
    on, low = min(reversed(closes[-LOW_BACK:]), key=lambda r: r[1])  # the newest when two are equal
    return {"level": f"{low:.2f}", "on": on, "away": str(Decimal(str(closes[-1][1] / low - 1)).quantize(Decimal("0.0001"), ROUND_HALF_UP))}


def price_room(closes: list[tuple[str, float]], amount: Decimal) -> dict | None:
    """closes: (day, adjusted close, nghìn đồng), oldest first. None without closes; a side with no old level is None, never made up."""
    if not closes:
        return None
    on, last = closes[-1]
    level = [c for _, c in closes]
    pivots = swings(level)["pivots"]
    above, below = levels_around(pivots, last)
    wave = wave_target(level, pivots)
    share = lambda v: str(Decimal(str(v)).quantize(Decimal("0.0001"), ROUND_HALF_UP))  # noqa: E731

    def side(p):
        away = p["price"] / last - 1
        return {"level": f"{p['price']:.2f}", "on": closes[p["at"]][0], "away": share(away), "money": str((Decimal(str(abs(away))) * amount).quantize(Decimal(1), ROUND_HALF_UP))}
    room = above["price"] / below["price"] - 1 if above and below else None
    return {"on": on, "close": f"{last:.2f}", "above": side(above) if above else None, "below": side(below) if below else None,
            "room": None if room is None else share(room), "wave": None if wave is None else f"{wave:.2f}", "low60": recent_low(closes), "narrow": room is not None and room < NARROW, "near_low": below is not None and last / below["price"] - 1 <= CLOSE_BY}
