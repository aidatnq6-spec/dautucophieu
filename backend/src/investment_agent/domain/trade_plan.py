"""Kế hoạch lúc mua (spec 2026-12-27-ke-hoach-luc-mua-design.md): the stop level and the targets the owner chose for a buy, kept with its Nhật ký
entry, and what the closes did afterwards. Price in đồng; levels in nghìn đồng, on the scale of the stored closes of that moment.

Stored closes are rewritten to a new scale after a dividend or an issue, so a plan keeps the newest close it was made beside (the anchor): the
same day's close today, over that one, moves the levels with the prices. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import Field, model_validator

from .models import ContractModel


class PlanTarget(ContractModel):
    name: Literal["old_high", "wave", "own"]
    level: Decimal = Field(gt=0, max_digits=12)


class PlanInput(ContractModel):
    price: Decimal = Field(gt=0, max_digits=15)
    stop: Decimal = Field(gt=0, max_digits=12)
    stop_from: Literal["old_low", "candle", "own"]
    targets: tuple[PlanTarget, ...] = Field(default=(), max_length=3)

    @model_validator(mode="after")
    def _sides(self):
        if self.stop * 1000 >= self.price:
            raise ValueError("the stop must be under the price")
        if any(t.level * 1000 <= self.price for t in self.targets):
            raise ValueError("a target must be above the price")
        if len({t.name for t in self.targets}) != len(self.targets):
            raise ValueError("a target is given twice")
        return self


class TradePlan(PlanInput):
    anchor_on: date | None = None
    anchor_close: Decimal | None = None


def anchored(plan: PlanInput, closes: list) -> TradePlan:
    """closes: [day, close] oldest first, as stored. With none stored the plan is still kept, without an anchor."""
    on, close = closes[-1] if closes else (None, None)
    return TradePlan(**plan.model_dump(include=set(PlanInput.model_fields)), anchor_on=on, anchor_close=close)


def _q(value: Decimal, unit: str) -> str:
    return format(value.quantize(Decimal(unit), ROUND_HALF_UP), "f")


def _result(plan: TradePlan, closes: list) -> dict:
    if plan.anchor_on is None or not plan.anchor_close:
        return {"status": "missing", "reason": "no_price_then"}
    since = plan.anchor_on.isoformat()
    then = next((Decimal(str(c)) for d, c in closes if d == since), None)
    if then is None:
        return {"status": "missing", "reason": "day_gone"}
    scale = then / plan.anchor_close
    after = [(d, Decimal(str(c))) for d, c in closes if d > since]
    if not after:
        return {"status": "waiting", "since": since}
    return {"status": "ok", "since": since, "to": after[-1][0], "stop_on": next((d for d, c in after if c < plan.stop * scale), None),
            "targets": {t.name: next((d for d, c in after if c >= t.level * scale), None) for t in plan.targets},
            "stop_now": None if scale == 1 else _q(plan.stop * scale, "0.01")}


def plan_view(plan: TradePlan, closes: list) -> dict:
    """Loss and gain as shares of the price, the ratio of each target, and the first close under the stop or at a target since."""
    risk = plan.price - plan.stop * 1000
    return {"loss": _q(risk / plan.price, "0.0001"),
            "targets": [{"name": t.name, "level": str(t.level), "gain": _q((t.level * 1000 - plan.price) / plan.price, "0.0001"),
                         "ratio": _q((t.level * 1000 - plan.price) / risk, "0.01")} for t in plan.targets],
            "result": _result(plan, closes)}
