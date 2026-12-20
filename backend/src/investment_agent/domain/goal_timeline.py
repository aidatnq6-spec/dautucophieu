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
