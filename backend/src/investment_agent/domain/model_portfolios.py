"""Danh mục mẫu (My Portfolio buổi 5, mục 4; owner, 26/12/2026): the lesson's three samples and the owner's own, bought on one day in the shares written and left alone, beside
VN-Index and the owner's books. Adjusted closes, so cash dividends are in the stocks and not in VN-Index. A look back; never a suggestion to buy."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from pydantic import Field, model_validator

from .models import ContractModel, UnsignedAmount
from .return_sources import fall

NEAR = timedelta(days=10)  # the first session on or after the day chosen must be this close
MAX_BASKETS = 10
LESSON = date(2024, 8, 19)


class Pick(ContractModel):
    symbol: Annotated[str, Field(pattern=r"^[A-Z0-9]{3,10}$")]
    weight: UnsignedAmount  # percent


class Basket(ContractModel):
    id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,32}$")]
    name: Annotated[str, Field(min_length=1, max_length=60)]
    start: date
    created_on: date | None = None  # the day it was kept: anything before it was picked knowing how it went
    picks: Annotated[tuple[Pick, ...], Field(min_length=1, max_length=20)]

    @model_validator(mode="after")
    def _whole(self):
        if len({p.symbol for p in self.picks}) != len(self.picks) or any(p.weight <= 0 for p in self.picks):
            raise ValueError("each stock once, with a share over zero")
        if abs(sum(p.weight for p in self.picks) - 100) > Decimal("0.05"):
            raise ValueError("shares add up to 100")
        return self


def _sample(key: str, name: str, symbols: str) -> Basket:
    each = ["16.67", "16.67", "16.67", "16.67", "16.66", "16.66"]  # the lesson gives no shares: spread evenly
    return Basket.model_validate({"id": key, "name": name, "start": LESSON.isoformat(), "created_on": LESSON.isoformat(), "picks": [{"symbol": s, "weight": w} for s, w in zip(symbols.split(), each)]})


SAMPLES = (_sample("1A", "1A: tăng trưởng lợi nhuận", "FPT DGW PC1 SSI MBB HPG"), _sample("1B", "1B: như 1A, thay MBB và PC1", "FPT DGW HAH SZC SSI HPG"),
           _sample("2A", "2A: năng động theo vĩ mô", "HSG ANV SSI PVT DGC HPG"))


def _s(v) -> str:
    v = Decimal(str(v)).quantize(Decimal("0.0001"), ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


def track(basket: Basket, closes: dict[str, dict[str, float]], index: dict[str, float]) -> dict:
    """Days on which a stock of the basket has no close are left out of the line; one without a close at the start stops the whole."""
    after = [d for d in sorted(index) if d >= basket.start.isoformat()]
    if len(after) < 2:
        return {"reason": "too_new", "missing": []}
    own = {p.symbol: closes.get(p.symbol) or {} for p in basket.picks}
    limit = (basket.start + NEAR).isoformat()
    missing = sorted(s for s, c in own.items() if not any(d in c for d in after if d <= limit))
    days = [d for d in after if all(d in c for c in own.values())]
    if missing or not days or days[0] > limit:
        return {"reason": "no_price", "missing": missing or sorted(own)}
    if len(days) < 2:
        return {"reason": "too_new", "missing": []}
    a, b = days[0], days[-1]
    share = {p.symbol: float(p.weight) / 100 for p in basket.picks}
    whole = sum(share.values())
    line = {d: sum(w / whole * own[s][d] / own[s][a] for s, w in share.items()) for d in days}
    now = {s: Decimal(str(w / whole * own[s][b] / own[s][a] / line[b])) for s, w in share.items()}
    weights = {s: v.quantize(Decimal("0.000001"), ROUND_HALF_UP) for s, v in now.items()}
    weights[max(weights, key=lambda s: weights[s])] += 1 - sum(weights.values())
    return {"reason": None, "missing": [], "from": a, "to": b, "return": _s(line[b] - 1), "index": _s(index[b] / index[a] - 1), "fall": fall([{"date": d, "portfolio": str(v)} for d, v in line.items()]),
            "index_fall": fall([{"date": d, "portfolio": str(index[d])} for d in days]), "picks": [{"symbol": p.symbol, "weight": format(p.weight, "f"), "return": _s(own[p.symbol][b] / own[p.symbol][a] - 1)} for p in basket.picks],
            "weights": {s: format(v, "f") for s, v in weights.items()}, "line": line}


def against_own(tracked: dict, series: list[dict], index: dict[str, float]) -> dict | None:
    """series: performance()["series"]. The basket, the books and VN-Index between the first and the last day both have."""
    if tracked["reason"] or not series:
        return None
    line, own = tracked["line"], {p["date"]: Decimal(p["portfolio"]) for p in series}
    days = sorted(line.keys() & own.keys())
    if len(days) < 2:
        return None
    a, b = days[0], days[-1]
    return {"from": a, "to": b, "own": _s(own[b] / own[a] - 1), "basket": _s(line[b] / line[a] - 1), "index": _s(index[b] / index[a] - 1)}
