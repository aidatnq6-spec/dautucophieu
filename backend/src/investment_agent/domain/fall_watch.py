"""Ngưỡng giảm của cả danh mục and Ngồi yên khi thị trường đi ngang (My Portfolio buổi 6). How far the whole account stands under its own highest level, how much of that VN-Index
explains, and what VN-Index did after past falls of the same size; and whether VN-Index is moving sideways while the owner turns the account over. Asks for a look, never says to sell."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from statistics import median
from typing import Annotated

from pydantic import Field

from .models import ContractModel

LIMIT = Decimal(15)             # percent, the lesson's; the owner took it 26/12/2026
YEAR, AFTER = 250, 120
BAND, SIDEWAYS = Decimal("0.10"), 60  # owner, 26/12/2026: highest over lowest close within 10% for 60 sessions
CALM = (Decimal("0.05"), Decimal("0.10"))  # the lesson: turn over 5 to 10% while the market goes nowhere


class FallLimit(ContractModel):
    limit: Annotated[Decimal, Field(ge=5, le=60)]


def _s(v, q: str = "0.0001") -> str:
    v = (Decimal(repr(v)) if isinstance(v, float) else v).quantize(Decimal(q), ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


def account_fall(series: list[dict], *, limit: Decimal, beta: Decimal | None) -> dict | None:
    """series: performance()["series"]; beta: today's, of the whole account with its cash. The split says how much VN-Index's own change since the peak would have taken off at that
    beta; the rest is the stocks chosen and what was bought and sold on the way."""
    if not series:
        return None
    peak = max(series, key=lambda p: (Decimal(p["portfolio"]), p["date"]))
    last = series[-1]
    now = Decimal(last["portfolio"]) / Decimal(peak["portfolio"]) - 1
    market = Decimal(last["vnindex"]) / Decimal(peak["vnindex"]) - 1
    part = beta * market if beta is not None else None
    return {"date": last["date"], "peak": peak["date"], "change": _s(now), "index": _s(market), "market_part": _s(part) if part is not None else None, "own_part": _s(Decimal(_s(now)) - Decimal(_s(part))) if part is not None else None,
            "beta": _s(beta, "0.01") if beta is not None else None, "hit": -now >= limit / 100, "room": _s(max(limit / 100 + now, Decimal(0))), "sessions": len(series)}


def index_falls(closes: dict[date, float], *, limit: Decimal) -> dict:
    """Each time VN-Index first closed `limit` percent under its highest close of a year (again only once back within a third of that): its change AFTER sessions on, and the lowest
    it went in the year after."""
    days, rows, armed, mark = sorted(closes), [], True, float(limit) / 100
    for i in range(YEAR, len(days)):
        under = closes[days[i]] / max(closes[d] for d in days[i - YEAR:i + 1]) - 1
        if armed and under <= -mark:
            armed = False
            start = closes[days[i]]
            rows.append({"date": days[i].isoformat(), "after": _s(closes[days[i + AFTER]] / start - 1) if i + AFTER < len(days) else None,
                         "lowest": _s(min(closes[d] for d in days[i:i + YEAR + 1]) / start - 1)})
        elif under > -mark / 3:
            armed = True
    done = [Decimal(r["after"]) for r in rows if r["after"] is not None]
    return {"since": days[YEAR].isoformat() if len(days) > YEAR else None, "count": len(rows), "judged": len(done), "higher": sum(v > 0 for v in done), "median": _s(median(done)) if done else None, "worst": _s(min(done)) if done else None, "rows": rows[::-1]}


def flat_run(closes: dict[date, float]) -> dict | None:
    """The longest run up to the last session whose highest close is no more than BAND over its lowest."""
    days = sorted(closes)
    if not days:
        return None
    low = high = closes[days[-1]]
    first = len(days) - 1
    for i in range(len(days) - 2, -1, -1):
        lo, hi = min(low, closes[days[i]]), max(high, closes[days[i]])
        if Decimal(repr(hi)) / Decimal(repr(lo)) - 1 > BAND:
            break
        low, high, first = lo, hi, i
    n = len(days) - first
    return {"from": days[first].isoformat(), "to": days[-1].isoformat(), "sessions": n, "low": _s(low, "0.01"), "high": _s(high, "0.01"), "last": _s(closes[days[-1]], "0.01"), "sideways": n >= SIDEWAYS}


def turned_over(events: list, series: list[dict], *, since: date) -> dict | None:
    """Orders from `since`: the mean of money bought and sold over the account's mean value, with the fees and taxes paid. None when no session of the span could be valued."""
    inside = [p for p in series if p["date"] >= since.isoformat()]
    average = sum((Decimal(p["value"]) for p in inside), Decimal(0)) / len(inside) if inside else Decimal(0)
    if average <= 0:
        return None
    orders = [e for e in events if e.type in ("buy", "sell") and since <= e.effective_at <= date.fromisoformat(inside[-1]["date"])]
    side = lambda kind: sum((e.quantity * Decimal(e.price) for e in orders if e.type == kind), Decimal(0))  # noqa: E731
    bought, sold = side("buy"), side("sell")
    share = (bought + sold) / 2 / average
    return {"from": inside[0]["date"], "to": inside[-1]["date"], "bought": _s(bought, "1"), "sold": _s(sold, "1"), "average": _s(average, "1"), "share": _s(share), "status": "under" if share < CALM[0] else "within" if share <= CALM[1] else "over",
            "cost": _s(sum((Decimal(e.fee) + Decimal(e.tax) for e in orders), Decimal(0)), "1"), "orders": len(orders), "opening": series[0]["date"] >= since.isoformat()}
