"""Kịch bản VN-Index (My Portfolio buổi 5, bài tập 1; owner, 26/12/2026): the owner's own bands of VN-Index, each with the share of the stock budget to have in stocks and
why; which band the index is in, and what the stocks held would gain or lose on the way to the others by their beta. Beside it, what high and low beta stocks really did
after VN-Index had fallen a fifth. Describes; never an order or a forecast."""

import hashlib
from bisect import bisect_right
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from statistics import fmean
from typing import Annotated

from pydantic import Field, model_validator

from .deploy_scenario import Percent
from .models import ContractModel, UnsignedAmount

YEAR, SETTLED = 250, 3        # sessions; a new band is told after three closes in it
FALL, REARM = 0.20, 0.05      # a fall of a fifth from the year's highest close; the next counts once the index is back within a twentieth
AFTER, SEEN = 120, 200        # sessions after; closes a stock needs among the 250 its beta is measured on


class Zone(ContractModel):
    floor: UnsignedAmount | None  # None: everything under the band above
    stocks: Percent
    reason: str = Field(default="", max_length=300)


class IndexPlan(ContractModel):
    zones: Annotated[tuple[Zone, ...], Field(min_length=2, max_length=6)]

    @model_validator(mode="after")
    def _downwards(self):
        floors = [z.floor for z in self.zones]
        if floors[-1] is not None or None in floors[:-1] or floors[-2] <= 0 or any(b >= a for a, b in zip(floors[:-1], floors[1:-1])):
            raise ValueError("zones run downwards and only the last has no floor")
        return self

    def key(self) -> str:
        """The edges alone: another share or reason is the same set of bands."""
        return hashlib.sha256("|".join(str(z.floor) for z in self.zones).encode()).hexdigest()[:12]


def _s(v, places: str = "0.0001") -> str:
    v = Decimal(str(v)).quantize(Decimal(places), ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


def _zone(plan: IndexPlan, value: float) -> int:
    return next(i for i, z in enumerate(plan.zones) if z.floor is None or Decimal(str(value)) >= z.floor)


def zones_view(plan: IndexPlan, closes: dict[date, float], *, beta: Decimal | None, held: Decimal) -> dict:
    """closes: VN-Index; beta and held: of the stocks held. reach: the nearest edge of another band, how far it is, and beta × that × the stocks held."""
    days = sorted(closes)
    at = [_zone(plan, closes[d]) for d in days]
    now = None
    if days:
        run = next((k for k, z in enumerate(reversed(at)) if z != at[-1]), len(at))
        now = {"date": days[-1].isoformat(), "value": _s(closes[days[-1]], "0.01"), "zone": at[-1], "since": days[-run].isoformat(), "sessions": run}
    rows = []
    for i, z in enumerate(plan.zones):
        ceiling, reach = plan.zones[i - 1].floor if i else None, None
        if now and i != now["zone"]:
            edge = z.floor if i < now["zone"] else ceiling
            change = edge / Decimal(str(closes[days[-1]])) - 1
            reach = {"level": format(edge, "f"), "change": _s(change), "effect": _s(held * beta * change, "1") if beta is not None else None}
        rows.append({"floor": format(z.floor, "f") if z.floor is not None else None, "ceiling": format(ceiling, "f") if ceiling is not None else None, "stocks": z.stocks, "reason": z.reason,
                     "sessions": at[-YEAR:].count(i), "reach": reach})
    return {"now": now, "rows": rows}


def zone_change(plan: IndexPlan, now: dict | None, told: dict | None) -> str | None:
    """"first" to keep the band silently (never told, or the edges were changed), "tell" once a new one has held SETTLED closes, None otherwise."""
    if now is None:
        return None
    if told is None or told.get("key") != plan.key():
        return "first"
    return "tell" if now["zone"] != told["zone"] and now["sessions"] >= SETTLED else None


def _beta(stock: dict[str, float], index: dict[str, float], days: list[str]) -> float | None:
    own = [d for d in days if d in stock]
    if len(own) < SEEN:
        return None
    x, y = [index[b] / index[a] - 1 for a, b in zip(own, own[1:])], [stock[b] / stock[a] - 1 for a, b in zip(own, own[1:])]
    mx, my = fmean(x), fmean(y)
    spread = sum((v - mx) ** 2 for v in x)
    return sum((p - mx) * (q - my) for p, q in zip(x, y)) / spread if spread else None


def beta_after_falls(stocks: dict[str, dict[str, float]], index: dict[str, float], *, least: int = 60) -> list[dict]:
    """Each time VN-Index first closed a fifth under its highest close of a year: the third of the stocks with the lowest beta and the third with the highest, over the next
    AFTER sessions; and the same from the lowest close of the year that followed, which nobody knew on the day."""
    days, out, armed = sorted(index), [], True

    def after(i: int) -> dict | None:
        if i + AFTER >= len(days):
            return None
        start, end, back = days[i], days[i + AFTER], days[i - YEAR:i + 1]
        ranked = sorted((b, s) for s, c in stocks.items() if c.get(start) and c.get(end) and (b := _beta(c, index, back)) is not None)
        if len(ranked) < least:
            return None
        n, grew = len(ranked) // 3, lambda part: _s(fmean(stocks[s][end] / stocks[s][start] - 1 for _, s in part))
        return {"date": start, "index_level": _s(index[start], "0.01"), "low": grew(ranked[:n]), "high": grew(ranked[-n:]), "index": _s(index[end] / index[start] - 1), "count": n}

    first = min((min(c) for c in stocks.values() if c), default=None)
    for i in range(max(YEAR, bisect_right(days, first) if first else len(days)), len(days)):
        under = index[days[i]] / max(index[d] for d in days[i - YEAR:i + 1]) - 1
        if armed and under <= -FALL:
            armed = False
            low = min(range(i, min(i + YEAR, len(days))), key=lambda k: index[days[k]])
            if row := after(i):
                out.append({**row, "bottom": after(low)})
        elif under > -REARM:
            armed = True
    return out
