"""Điểm dừng lỗ trước khi mua (DHE Bài 04, spec 2026-12-27-diem-dung-lo-design.md): the two levels the lesson puts a stop at, the low of the
newest candle and the newest old low still under the price, and the old high the price has just closed over (Elliott, Bài 07), each with what the
buy would lose there. Levels to look at, never an order."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .swings import swings

REACH = 250  # sessions an old low stays in view, as on Phá đỉnh, thủng đáy
FRESH = 20   # sessions after the close over an old high that it still counts as just passed, as Chờ vượt đỉnh sóng 1


def _passed(closes: list[float], pivots: list[dict]) -> tuple[dict, int] | None:
    """The newest high followed by a low above the low before it, and the first close over it, within FRESH sessions; None when that low was lost
    since or the price is back at the high or under it."""
    for start, top, low in reversed(list(zip(pivots, pivots[1:], pivots[2:]))):
        if top["kind"] != "high" or low["price"] <= start["price"]:
            continue
        on = next((i for i in range(low["known"], len(closes)) if closes[i] > top["price"] or closes[i] < low["price"]), None)
        if on is not None and closes[on] > top["price"] and len(closes) - 1 - on <= FRESH and min(closes[on:]) >= low["price"] and closes[-1] > top["price"]:
            return top, on
    return None


def stop_levels(closes: list[tuple[str, float]], bars: list[tuple[date, Decimal, Decimal, Decimal, int]], amount: Decimal) -> dict:
    """closes: (day, adjusted close, nghìn đồng), oldest first; bars: (day, high, low, close, volume). The candle's low is taken as a share of
    that day's close, so bars on another price scale do no harm. A level that cannot be read is None with a reason, never filled in."""
    if not closes:
        return {"status": "missing"}
    on, last = closes[-1]

    def at(level: float, day: str) -> dict:
        away = Decimal(str(level)) / Decimal(str(last)) - 1
        return {"level": f"{level:.2f}", "on": day, "away": str(away.quantize(Decimal("0.0001"), ROUND_HALF_UP)),
                "loss": str((-away * amount).quantize(Decimal(1), ROUND_HALF_UP))}
    bar = next((b for b in reversed(bars) if b[0].isoformat() == on and b[3] > 0 and b[2] > 0), None)
    low = last * float(bar[2] / bar[3]) if bar else None
    candle, why = (None, "no_bar") if low is None else (None, "at_low") if low >= last else (at(low, on), None)
    prices = [c for _, c in closes]
    pivots = swings(prices)["pivots"]
    passed = _passed(prices, pivots)
    old = next((p for p in reversed(pivots) if p["kind"] == "low" and p["price"] < last and p["at"] >= len(closes) - REACH), None)
    return {"status": "ok", "on": on, "close": f"{last:.2f}", "candle": candle, "candle_reason": why,
            "passed": {**at(passed[0]["price"], closes[passed[0]["at"]][0]), "broke": closes[passed[1]][0]} if passed else None, "old_low": at(old["price"], closes[old["at"]][0]) if old else None}
