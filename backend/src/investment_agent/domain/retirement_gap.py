"""Khoảng thiếu khi nghỉ hưu (spec 2026-12-26 WI buổi 4): the monthly spending a pension will not cover, in today's money, and the capital that would.
The return above inflation is the plain difference of the two rates, as in passive_income.real_target. A calculation on the owner's own
assumptions, not a forecast. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import Field, field_validator

from .deposit_book import _whole
from .models import ContractModel, UnsignedAmount


class RetirementPlan(ContractModel):
    year: int = Field(strict=True, ge=2000, le=2120)  # retired from January of this year
    pension: UnsignedAmount  # đồng a month; 0 = none expected
    pension_in: Literal["today", "then"] = "today"  # at today's prices, or the đồng of the year itself
    spending: UnsignedAmount | None = None  # a month at today's prices; None = the spending entered at Sức khỏe tài chính
    lasts: int | None = Field(default=None, strict=True, ge=1, le=60)  # years the money must last; None = only the capital kept whole

    _whole_pension = field_validator("pension")(_whole)

    @field_validator("spending")
    @classmethod
    def _spends(cls, v):
        if v is not None and (v <= 0 or v != v.to_integral_value()):
            raise ValueError("spending must be a whole amount above zero")
        return v


def _vnd(value: Decimal) -> str:
    return format(value.quantize(Decimal(1), ROUND_HALF_UP), "f")


def retirement_gap(plan: RetirementPlan, *, spending: Decimal, rate: Decimal, inflation: Decimal, capital: Decimal | None, contribution: Decimal, today: date) -> dict:
    """rate, inflation: percent a year. Every amount at today's prices unless its name ends in _then. capital None: not known, so nothing is projected."""
    months = max((plan.year - today.year) * 12 - (today.month - 1), 0)
    prices = (1 + inflation / 100) ** (Decimal(months) / 12)
    pension = plan.pension / prices if plan.pension_in == "then" else plan.pension
    gap, real = spending - pension, rate - inflation
    out = {"months": months, "spending": _vnd(spending), "pension": _vnd(pension), "gap": _vnd(max(gap, Decimal(0))), "gap_then": _vnd(max(gap, Decimal(0)) * prices),
           "real_rate": str(real.quantize(Decimal("0.01"), ROUND_HALF_UP)), "forever": None, "for_years": None, "need": None, "need_then": None, "have": None, "short": None, "extra": None}
    if gap <= 0:
        return {**out, "status": "covered", "spare": _vnd(-gap)}
    i = real / 1200
    grown = (1 + i) ** months
    saved = Decimal(months) if i == 0 else (grown - 1) / i  # what one đồng a month grows to
    forever = gap * 12 / (real / 100) if real > 0 else None
    n = plan.lasts * 12 if plan.lasts else None
    for_years = None if n is None else gap * n if i == 0 else gap * (1 - (1 + i) ** -n) / i
    need = for_years if for_years is not None else forever
    out |= {"spare": None, "forever": _vnd(forever) if forever is not None else None, "for_years": _vnd(for_years) if for_years is not None else None}
    if need is None:
        return {**out, "status": "not_above_inflation"}
    out |= {"need": _vnd(need), "need_then": _vnd(need * prices)}
    if capital is None:
        return {**out, "status": "no_capital"}
    have = capital * grown + contribution * saved
    short = max(need - have, Decimal(0))
    return {**out, "status": "short" if short > 0 else "enough", "have": _vnd(have), "short": _vnd(short), "extra": _vnd(short / saved) if short > 0 and saved > 0 else None}
