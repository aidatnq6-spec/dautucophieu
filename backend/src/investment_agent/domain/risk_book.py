"""Sổ rủi ro TARA (My Portfolio buổi 6): the risks the owner writes down, each marked for how likely and how heavy it is, in the lesson's four cells. The marks are the owner's;
a light of Vĩ mô that changed since the marking, or the day set to look again, only asks for a new look. Never an order."""

from datetime import date
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .macro_signals import LEVEL_WORD, SIGNALS
from .models import ContractModel

CELLS = {(True, True): "avoid", (False, True): "transfer", (True, False): "reduce", (False, False): "accept"}  # (likely, heavy)
CELL_NAME = {"avoid": "Tránh", "transfer": "Chuyển giao", "reduce": "Giảm bớt", "accept": "Chấp nhận"}
MAX_RISKS, MAX_MARKS = 30, 20


class RiskInput(ContractModel):
    id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")]
    name: Annotated[str, Field(min_length=1, max_length=150)]
    symbol: Annotated[str, Field(pattern=r"^[A-Z0-9]{3,10}$")] | None = None  # None: a risk to the whole market
    likely: bool
    heavy: bool
    action: Annotated[str, Field(max_length=500)] = ""
    light: str | None = None
    review_on: date | None = None

    @model_validator(mode="after")
    def _known(self):
        if self.light is not None and self.light not in SIGNALS:
            raise ValueError("unknown light")
        if not self.name.strip():
            raise ValueError("a risk needs a name")
        return self


class Mark(ContractModel):
    on: date
    cell: Literal["avoid", "transfer", "reduce", "accept"]


class Risk(RiskInput):
    marked_on: date                 # the day the owner last marked it or said it still stands
    light_level: str | None = None  # the light on that day; None when it had no figure
    marks: list[Mark] = []          # one per change of cell, oldest first


def cell(r: RiskInput) -> str:
    return CELLS[(r.likely, r.heavy)]


def _level(lights: dict[str, dict], key: str | None) -> str | None:
    return level if key and (level := (lights.get(key) or {}).get("level")) in LEVEL_WORD else None


def saved(entry: RiskInput, before: Risk | None, *, lights: dict[str, dict], today: date) -> Risk:
    """What is kept of a risk just marked; saving it is looking at it again."""
    marks = list(before.marks) if before else []
    if not marks or marks[-1].cell != cell(entry):
        marks.append(Mark(on=today, cell=cell(entry)))
    return Risk(**entry.model_dump(include=set(RiskInput.model_fields)), marked_on=today, light_level=_level(lights, entry.light), marks=marks[-MAX_MARKS:])


def reasons(r: Risk, *, lights: dict[str, dict], today: date) -> list[dict]:
    """Why this risk asks for a new look: its light stands at another level than on the day it was marked, or its day has come. A light without a figure asks nothing."""
    out, now = [], _level(lights, r.light)
    if now and now != r.light_level and (r.light_level or now != "green"):
        out.append({"kind": "light", "name": SIGNALS[r.light].name, "before": r.light_level, "now": now, "key": f"light:{r.marked_on}:{now}"})
    if r.review_on and r.review_on <= today:
        out.append({"kind": "day", "day": r.review_on.isoformat(), "key": f"day:{r.review_on}"})
    return out


def book_rows(risks: list[Risk], *, lights: dict[str, dict], today: date) -> list[dict]:
    order = ["avoid", "transfer", "reduce", "accept"]
    rows = [{**r.model_dump(mode="json"), "cell": cell(r), "light_now": _level(lights, r.light), "light_name": SIGNALS[r.light].name if r.light else None, "look": reasons(r, lights=lights, today=today)} for r in risks]
    return sorted(rows, key=lambda r: (order.index(r["cell"]), not r["look"], r["name"]))
