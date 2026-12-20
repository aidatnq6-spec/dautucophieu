"""Trục thời gian các mục tiêu lớn: the owner's big spendings with their days, kept apart from the confirmed profile so that trying a plan changes
neither the money for stocks nor its confirmation. Personal data; never sent to a model."""

from collections import Counter
from datetime import date
from decimal import Decimal

from pydantic import Field, field_validator, model_validator

from .deposit_book import _whole
from .models import ContractModel, UnsignedAmount


class BigGoal(ContractModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    name: str = Field(min_length=1, max_length=60, pattern=r"\S")
    due: date
    amount: UnsignedAmount
    funded: UnsignedAmount = Decimal(0)  # already set aside for it

    _whole_amounts = field_validator("amount", "funded")(_whole)

    @field_validator("amount")
    @classmethod
    def _something(cls, value):
        if value <= 0:
            raise ValueError("a goal needs an amount")
        return value


class GoalPlan(ContractModel):
    goals: tuple[BigGoal, ...] = Field(default=(), max_length=20)
    available: UnsignedAmount = Decimal(0)  # ready for the goals together, on top of what each one has
    monthly: UnsignedAmount | None = None  # None = the average of the last closed months of Thu chi hằng tháng
    loans_apart: bool = False  # the monthly money is before the loans' payments

    _whole_amounts = field_validator("available", "monthly")(_whole)

    @model_validator(mode="after")
    def _unique(self):
        if any(n > 1 for n in Counter(g.id for g in self.goals).values()):
            raise ValueError("goal ids must be unique")
        return self


def timeline(today: date, *, start: Decimal, monthly: Decimal, goals: tuple[BigGoal, ...], loan_payments: list[Decimal]) -> dict:
    """The page's own sums (goal-timeline-calc.ts; both are tested over goal-timeline-cases.json): the goals in the order of their days against the
    money put by, counted again from nothing after a shortfall. needed: the monthly amount that meets every goal on its day, None when one due this
    month is not covered."""
    def paid(months: int) -> Decimal:
        return sum(loan_payments[:months], Decimal(0))
    rows, balance, at, total, needed = [], start, 0, Decimal(0), Decimal(0)
    for g in sorted((g for g in goals if g.due >= today), key=lambda g: g.due):
        months = (g.due.year - today.year) * 12 + g.due.month - today.month
        need = max(g.amount - g.funded, Decimal(0))
        have = balance + monthly * (months - at) - (paid(months) - paid(at))
        short = max(need - have, Decimal(0))
        rows.append({"id": g.id, "name": g.name, "due": g.due, "months": months, "need": need, "have": have, "short": short})
        at, balance, total = months, Decimal(0) if short > 0 else have - need, total + need
        missing = total + paid(months) - start
        if months == 0:
            needed = None if missing > 0 else needed
        elif needed is not None:
            needed = max(needed, missing / months)
    return {"rows": rows, "needed": needed}
