"""VN-Index khi bỏ nhóm Vingroup on Thị trường (spec 2026-12-26 dự đoán 2027): each ticker's change weighted by its size at the start, for the whole
market, without Vingroup, and by size group. Pure: public figures only; a ticker with no price or share count at the start is counted, not guessed."""

from __future__ import annotations

import statistics
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .cheap_moments import VIN

PERIODS = ("quarter", "two_quarters", "year", "two_years")  # from the start of this quarter, the one before, this year, last year
GROUPS = (("top30", 0, 30), ("next70", 30, 100), ("rest", 100, None))
CARRY, SHOWN = timedelta(days=30), 5
Points = list[tuple[date, Decimal]]


def _q(v: Decimal) -> str:
    return str(v.quantize(Decimal("0.0001"), ROUND_HALF_UP))


def start_day(end: date, period: str) -> date:
    """Always a quarter's last day: share counts are published for that day, so a bonus issue never sets a split price beside an unsplit count."""
    n = end.year * 4 + (end.month - 1) // 3  # the quarter `end` is in
    n = {"quarter": n, "two_quarters": n - 1, "year": end.year * 4, "two_years": end.year * 4 - 4}[period]
    return date(n // 4, n % 4 * 3 + 1, 1) - timedelta(days=1)


def price_on(points: Points, day: date) -> Decimal | None:
    return next((v for d, v in reversed(points) if d <= day), None) if any(day - CARRY <= d <= day for d, _ in points) else None


def _group(rows: list[dict]) -> dict | None:
    if not rows:
        return None
    cap = sum((r["cap"] for r in rows), Decimal(0))
    return {"tickers": len(rows), "change": _q(sum((r["cap"] * r["change"] for r in rows), Decimal(0)) / cap), "median": _q(statistics.median(r["change"] for r in rows)),
            "up": sum(r["change"] > 0 for r in rows), "down": sum(r["change"] < 0 for r in rows)}


def index_without(tickers: dict[str, dict], *, start: date, end: date) -> dict:
    """tickers: symbol -> {"cap": its value at the start or None, "prices": adjusted closes}."""
    rows, left_out = [], 0
    for symbol, t in tickers.items():
        a, b = price_on(t["prices"], start), price_on(t["prices"], end)
        if not t["cap"] or a is None or b is None:
            left_out += 1
            continue
        rows.append({"symbol": symbol, "cap": t["cap"], "change": b / a - 1})
    rows.sort(key=lambda r: (-r["cap"], r["symbol"]))
    total = sum((r["cap"] for r in rows), Decimal(0))
    moved = sorted(({"symbol": r["symbol"], "change": _q(r["change"]), "weight": _q(r["cap"] / total), "points": _q(r["cap"] / total * r["change"])} for r in rows),
                   key=lambda r: (-Decimal(r["points"]), r["symbol"]))
    return {"all": _group(rows), "without": _group([r for r in rows if r["symbol"] not in VIN]), "vin": [r for r in moved if r["symbol"] in VIN],
            "groups": [{"group": name, **g} for name, lo, hi in GROUPS if (g := _group(rows[lo:hi]))],
            "pulled_up": [r for r in moved if Decimal(r["points"]) > 0][:SHOWN], "pulled_down": [r for r in reversed(moved) if Decimal(r["points"]) < 0][:SHOWN], "left_out": left_out}
