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


def price_room(closes: list[tuple[str, float]], amount: Decimal) -> dict | None:
    """closes: (day, adjusted close, nghìn đồng), oldest first. None without closes; a side with no old level is None, never made up."""
    if not closes:
        return None
    on, last = closes[-1]
    above, below = levels_around(swings([c for _, c in closes])["pivots"], last)
    share = lambda v: str(Decimal(str(v)).quantize(Decimal("0.0001"), ROUND_HALF_UP))  # noqa: E731

    def side(p):
        away = p["price"] / last - 1
        return {"level": f"{p['price']:.2f}", "on": closes[p["at"]][0], "away": share(away), "money": str((Decimal(str(abs(away))) * amount).quantize(Decimal(1), ROUND_HALF_UP))}
    room = above["price"] / below["price"] - 1 if above and below else None
    return {"on": on, "close": f"{last:.2f}", "above": side(above) if above else None, "below": side(below) if below else None,
            "room": None if room is None else share(room), "narrow": room is not None and room < NARROW, "near_low": below is not None and last / below["price"] - 1 <= CLOSE_BY}
