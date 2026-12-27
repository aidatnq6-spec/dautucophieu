"""Điểm dừng lỗ trước khi mua (DHE Bài 04, spec 2026-12-27-diem-dung-lo-design.md): the two levels the lesson puts a stop at, the low of the
newest candle and the newest old low still under the price, each with what the buy would lose there. Levels to look at, never an order."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .swings import swings

REACH = 250  # sessions an old low stays in view, as on Phá đỉnh, thủng đáy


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
    old = next((p for p in reversed(swings([c for _, c in closes])["pivots"]) if p["kind"] == "low" and p["price"] < last and p["at"] >= len(closes) - REACH), None)
    return {"status": "ok", "on": on, "close": f"{last:.2f}", "candle": candle, "candle_reason": why, "old_low": at(old["price"], closes[old["at"]][0]) if old else None}
