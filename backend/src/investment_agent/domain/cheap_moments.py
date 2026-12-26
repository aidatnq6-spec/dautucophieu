"""Rẻ như 2022, nhưng khác gì? on Thống kê lịch sử (spec 2026-12-26 dự đoán 2027): today beside VN-Index's earlier deep falls. A cheap P/E divides by
profits already published, so each low also shows what the next four quarters' profits did. Pure: public figures only, no forecast."""

from __future__ import annotations

from collections import deque
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .market_phase import BEAR, CORRECTION, PEAK_WINDOW

VIN = frozenset({"VIC", "VHM", "VRE", "VPL"})
STALE = timedelta(days=14)
Points = list[tuple[date, Decimal]]


def _q(v: Decimal) -> str:
    return str(v.quantize(Decimal("0.0001"), ROUND_HALF_UP))


def deep_falls(closes: Points) -> list[dict]:
    """Every fall of 20% or more below the highest close of the past year; over once the index is back within 10% of that high."""
    out: list[dict] = []
    highs: deque = deque()  # (day, close), closes falling: the first is the year's high
    current = None
    for day, close in closes:
        while highs and highs[-1][1] <= close:
            highs.pop()
        highs.append((day, close))
        while highs[0][0] < day - PEAK_WINDOW:
            highs.popleft()
        high_day, high = highs[0]
        depth = close / high - 1
        if current is None:
            if depth <= BEAR:
                current = {"high_date": high_day, "high": high, "date": day, "close": close}
        elif depth > CORRECTION:
            out.append({**current, "open": False})
            current = None
        elif close < current["close"]:
            current |= {"high_date": high_day, "high": high, "date": day, "close": close}
    return out + ([{**current, "open": True}] if current else [])


def shift(quarter: str, by: int) -> str:
    n = int(quarter[:4]) * 4 + int(quarter[-1]) - 1 + by
    return f"{n // 4}-Q{n % 4 + 1}"


def four_quarters(quarters: dict[str, dict], last: str) -> Decimal | None:
    got = [quarters.get(shift(last, -i), {}).get("npat_parent") for i in range(4)]
    return None if any(v is None for v in got) else sum((Decimal(v) for v in got), Decimal(0))


def profit_change(quarters: dict[str, dict[str, dict]], last: str, *, skip: frozenset = frozenset()) -> dict | None:
    """Parent profit of the four quarters to `last` against the four before, over the tickers that have all eight."""
    pairs = [(b, a) for s, q in quarters.items() if s not in skip
             and (b := four_quarters(q, shift(last, -4))) is not None and (a := four_quarters(q, last)) is not None]
    before, after = sum((b for b, _ in pairs), Decimal(0)), sum((a for _, a in pairs), Decimal(0))
    if before <= 0:
        return None
    return {"change": _q(after / before - 1), "tickers": len(pairs), "up": sum(a > b for b, a in pairs)}


def under_the_low(prices: dict[str, Points], quarters: dict[str, dict[str, dict]], *, year: int, then: str, now: str) -> dict:
    """Tickers priced under their own lowest close of `year` (adjusted prices), and those of them earning more than then."""
    newest = max((p[-1][0] for p in prices.values() if p), default=None)
    compared, under, rows = 0, 0, []
    for symbol, points in prices.items():
        lows = [v for d, v in points if d.year == year]
        if not lows or newest - points[-1][0] > STALE:
            continue
        compared += 1
        day, price = points[-1]
        low = min(lows)
        if price >= low:
            continue
        under += 1
        a, b = four_quarters(quarters.get(symbol, {}), then), four_quarters(quarters.get(symbol, {}), now)
        if a is not None and b is not None and b > a > 0:
            rows.append({"symbol": symbol, "price": format(price, "f"), "date": day.isoformat(), "low": format(low, "f"), "gap": _q(price / low - 1),
                         "profit_then": format(a, "f"), "profit_now": format(b, "f"), "profit_change": _q(b / a - 1)})
    return {"year": year, "compared": compared, "under": under, "then": then, "now": now, "rows": sorted(rows, key=lambda r: (Decimal(r["gap"]), r["symbol"]))}
