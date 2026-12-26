"""Sổ dự báo on Nhật ký (spec 2026-12-26 dự đoán 2027): what someone said would happen, in a form figures can settle, and whether it did. A forecast
is never rewritten, only removed. Three ways to settle: the figure on the due day, a level reached before it, or the day the lowest (highest) figure
of the whole time fell on. Settled only by stored figures; with none, it says why. Pure: no I/O."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from .models import ContractModel

NEAR = timedelta(days=45)  # a monthly figure still speaks for a day this far on; anything older does not
METRIC = r"^(VNINDEX|VNINDEX_PE|VNINDEX_PB|S:[A-Z0-9]{1,10}|M:[a-z0-9_]{1,60})$"
MAX_FORECASTS = 200
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Points = list[tuple[date, Decimal]]


class Forecast(ContractModel):
    """at: within [low, high] on the due day; touch: reaches `level` (going up or down) by then; bottom, top: the lowest, highest figure of
    made_on..due falls on a day in [window_from, window_to]."""
    who: Text = Field(max_length=80)
    text: Text = Field(max_length=500)
    metric: str = Field(pattern=METRIC)
    kind: Literal["at", "touch", "bottom", "top"]
    made_on: date
    due: date
    low: Decimal | None = Field(default=None, allow_inf_nan=False)
    high: Decimal | None = Field(default=None, allow_inf_nan=False)
    level: Decimal | None = Field(default=None, allow_inf_nan=False)
    direction: Literal["up", "down"] | None = None
    window_from: date | None = None
    window_to: date | None = None

    @model_validator(mode="after")
    def fits(self):
        ranged, touching, timed = self.low is not None or self.high is not None, self.level is not None or self.direction is not None, self.window_from or self.window_to
        if self.due <= self.made_on:
            raise ValueError("due after made_on")
        if self.kind == "at":
            ok = ranged and not touching and not timed and (self.low is None or self.high is None or self.low <= self.high)
        elif self.kind == "touch":
            ok = self.level is not None and self.direction is not None and not ranged and not timed
        else:
            ok = bool(self.window_from and self.window_to) and not ranged and not touching and self.made_on <= self.window_from <= self.window_to <= self.due
        if not ok:
            raise ValueError("fields do not fit the kind")
        return self


def _point(p: tuple[date, Decimal]) -> dict:
    return {"date": p[0].isoformat(), "value": format(p[1], "f")}


def settle(f: Forecast, points: Points) -> dict:
    """status: right | wrong | waiting (leaning: what today's figures would say) | unknown (reason)."""
    out = {"status": "waiting", "leaning": None, "reason": None, "decided_by": None, "latest": _point(points[-1]) if points else None}
    if not points:
        return {**out, "status": "unknown", "reason": "no_figures"}
    over = points[-1][0] > f.due  # a figure after the due day: everything up to it is in
    inside = [p for p in points if f.made_on <= p[0] <= f.due]
    if f.kind == "at":
        last = next((p for p in reversed(points) if p[0] <= f.due), None)
        if over and (last is None or f.due - last[0] > NEAR):
            return {**out, "status": "unknown", "reason": "gap_at_due"}
        if last is None:
            return out
        right = (f.low is None or last[1] >= f.low) and (f.high is None or last[1] <= f.high)
        return {**out, "status": ("right" if right else "wrong") if over else "waiting", "leaning": right, "decided_by": _point(last)}
    # The other two look at the whole time: the figures must reach back to its start.
    start = next((p for p in reversed(points) if p[0] <= f.made_on), None)
    late = (start is None or f.made_on - start[0] > NEAR) and (not inside or inside[0][0] - f.made_on > NEAR)
    if f.kind == "touch":
        hit = next((p for p in inside if (p[1] >= f.level if f.direction == "up" else p[1] <= f.level)), None)
        if hit:
            return {**out, "status": "right", "leaning": True, "decided_by": _point(hit)}
        if over:
            return {**out, "status": "unknown", "reason": "late_start"} if late or not inside else {**out, "status": "wrong", "leaning": False}
        return {**out, "leaning": False}
    if late and (inside or over):
        return {**out, "status": "unknown", "reason": "late_start"}
    if not inside:
        return out
    best = (min if f.kind == "bottom" else max)(v for _, v in inside)
    days = [p for p in inside if p[1] == best]
    within = next((p for p in days if f.window_from <= p[0] <= f.window_to), None)
    right, shown = within is not None, within or days[0]
    # Once the window is over a figure beyond its own extreme settles it early; otherwise only the due day does.
    gone = inside[-1][0] > f.window_to and not right
    return {**out, "status": ("right" if right else "wrong") if over or gone else "waiting", "leaning": right if inside[-1][0] >= f.window_from else None, "decided_by": _point(shown)}


def scoreboard(settled: list[tuple[str, str]]) -> list[dict]:
    """(who, status) of every forecast -> each person's right, wrong and still open, most settled first."""
    by: dict[str, dict] = defaultdict(lambda: {"right": 0, "wrong": 0, "waiting": 0, "unknown": 0})
    for who, status in settled:
        by[who][status] += 1
    return sorted(({"who": who, **n} for who, n in by.items()), key=lambda r: (-(r["right"] + r["wrong"]), r["who"]))
