"""Sáu bước trước khi mua (DHE Bài 09, spec 2026-12-27-sau-buoc-design.md): the lesson's first three steps read from the closes (old levels,
way, place of the weekly MACD) and how many of four bad signs a ticker shows. The frame and the strategy are the owner's: measured on VN100, the
lesson's way of joining the steps into "buy now" or "wait" did not tell good tickers from bad, so the app does not conclude."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from .macd_state import case_now
from .models import ContractModel
from .moving_averages import sma, week_states, weeks
from .price_room import CLOSE_BY, NARROW, levels_around
from .sideways import flat_now
from .swings import swings

SIGNS = ("week_down", "under_ma50", "near_low", "narrow")


class StepsInput(ContractModel):
    frame: Literal["month", "week", "day"]
    strategy: Literal["buy_now", "wait_buy", "sell_now", "wait_sell", "stay_out"]


class StepsChoice(StepsInput):
    """What was chosen, and the signs of that evening; on None when no price was stored."""
    on: date | None = None
    signs: tuple[Literal["week_down", "under_ma50", "near_low", "narrow"], ...] = ()
    unknown: int = 0


def signs(close: float, *, average: float | None, above: dict | None, below: dict | None, week: str | None) -> dict[str, bool | None]:
    """Each of SIGNS: True, False, or None when there is too little price to say. No old level on a side means that sign is not there."""
    return {"week_down": None if week is None else week == "down", "under_ma50": None if average is None else close < average,
            "near_low": below is not None and close / below["price"] - 1 <= CLOSE_BY,
            "narrow": above is not None and below is not None and above["price"] / below["price"] - 1 < NARROW}


def six_steps(closes: list[tuple[str, float]], now: datetime) -> dict | None:
    """closes: (day, adjusted close, nghìn đồng), oldest first; weeks are finished ones at `now` (Vietnam's clock)."""
    if not closes:
        return None
    on, last = closes[-1]
    level = [c for _, c in closes]
    dow = swings(level)
    above, below = levels_around(dow["pivots"], last)
    done = weeks([(date.fromisoformat(d), c) for d, c in closes], now)
    week = (week_states([c for *_, c in done]) or [None])[-1]
    case = case_now([(start, c) for _, start, c in done])
    found = signs(last, average=sma(level, 50)[-1], above=above, below=below, week=week)
    side = lambda p: {"level": p["price"], "on": closes[p["at"]][0], "away": round(p["price"] / last - 1, 4)} if p else None  # noqa: E731
    return {"on": on, "close": last, "above": side(above), "below": side(below), "room": round(above["price"] / below["price"] - 1, 4) if above and below else None,
            "week": week, "week_on": done[-1][1].isoformat() if done else None, "dow": dow["state"][-1], "macd_week": case["case"] if case else None,
            "flat": flat_now(level, [c for *_, c in done]), "signs": found, "count": sum(v is True for v in found.values()), "unknown": sum(v is None for v in found.values())}
