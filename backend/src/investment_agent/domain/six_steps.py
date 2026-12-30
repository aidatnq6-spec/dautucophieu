"""Sáu bước trước khi mua (DHE Bài 09, spec 2026-12-27-sau-buoc-design.md): the lesson's first three steps read from the closes (old levels,
way, place of the weekly MACD) and how many of four bad signs a ticker shows. The frame and the strategy are the owner's: measured on VN100, the
lesson's way of joining the steps into "buy now" or "wait" did not tell good tickers from bad, so the app does not conclude."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from .bad_signs import signs
from .breakouts import first_breaks
from .macd_state import case_now
from .models import ContractModel
from .moving_averages import sma, week_states, weeks
from .price_room import levels_around
from .sideways import flat_now
from .swings import swings


class StepsInput(ContractModel):
    frame: Literal["month", "week", "day"]
    strategy: Literal["buy_now", "wait_buy", "sell_now", "wait_sell", "stay_out"]


class StepsChoice(StepsInput):
    """What was chosen, and the signs of that evening; on None when no price was stored."""
    on: date | None = None
    signs: tuple[Literal["week_down", "under_ma50", "near_low", "narrow"], ...] = ()
    unknown: int = 0


FRESH = 3  # sessions after the break in which waiting for a dip was measured clearly worse (Elliott Bài 23, 30/12/2026)


def _over(closes: list[tuple[str, float]], pivots: list[dict]) -> dict | None:
    """The close over an old high of the last FRESH sessions that still holds: the newest one, and the farthest level it passed."""
    level, none = [c for _, c in closes], [None] * len(closes)
    found = [p for p in first_breaks(level, none, none, pivots) if p["kind"] == "high" and p["closed"] is not None
             and p["closed"] >= len(level) - 1 - FRESH and level[-1] > p["price"]]
    if not found:
        return None
    p = max(found, key=lambda p: (p["closed"], p["price"]))
    return {"level": p["price"], "level_on": closes[p["at"]][0], "on": closes[p["closed"]][0], "ago": len(level) - 1 - p["closed"]}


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
            "over": _over(closes, dow["pivots"]), "flat": flat_now(level, [c for *_, c in done]), "signs": found, "count": sum(v is True for v in found.values()), "unknown": sum(v is None for v in found.values())}
