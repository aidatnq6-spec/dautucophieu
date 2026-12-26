"""Kịch bản giải ngân P × Q (My Portfolio buổi 2, mục 6; owner, 26/12/2026): the stock budget is a ceiling, and how much of it is put to work follows the owner's own
share for each of four cells. P: VN-Index's P/E against the middle of its last five years. Q: the matched turnover of 20 sessions against 120. What VN-Index did a
year after each cell is told with the number of separate spells, for the sessions overlap and the spells are few. Describes; never an order or a forecast."""

from bisect import bisect_left, insort
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from statistics import median
from typing import Annotated

from pydantic import Field

from .models import ContractModel

CELLS = ("cheap_strong", "cheap_weak", "dear_strong", "dear_weak")
WINDOW, FAST, SLOW, AFTER, APART = 1250, 20, 120, 250, 60  # sessions: five years, a month, half a year, a year, and the gap that parts two spells
SETTLED = 10  # sessions a new cell holds before it is told
Percent = Annotated[int, Field(strict=True, ge=0, le=100)]
_Q2, _Q4 = Decimal("0.01"), Decimal("0.0001")


class DeployPlan(ContractModel):
    """Percent of the stock budget to have in stocks, for each cell."""
    cheap_strong: Percent
    cheap_weak: Percent
    dear_strong: Percent
    dear_weak: Percent


def readings(pe: dict[date, float], value: dict[date, float]) -> list[dict]:
    """One row a session with both figures, from the first with five years of P/E and half a year of turnover behind it."""
    traded = sorted(value)
    place = {d: i for i, d in enumerate(traded)}
    sums = [0.0]
    for d in traded:
        sums.append(sums[-1] + value[d])
    window, days, out = [], sorted(pe), []
    for i, d in enumerate(days):
        insort(window, pe[d])
        if i >= WINDOW:
            window.pop(bisect_left(window, pe[days[i - WINDOW]]))
        at = place.get(d)
        if i < WINDOW - 1 or at is None or at < SLOW - 1:
            continue
        middle = (window[(WINDOW - 1) // 2] + window[WINDOW // 2]) / 2
        fast, slow = (sums[at + 1] - sums[at + 1 - FAST]) / FAST, (sums[at + 1] - sums[at + 1 - SLOW]) / SLOW
        out.append({"date": d, "pe": pe[d], "median": middle, "fast": fast, "slow": slow, "cell": f"{'cheap' if pe[d] <= middle else 'dear'}_{'strong' if fast >= slow else 'weak'}"})
    return out


def cell_now(rows: list[dict]) -> dict | None:
    if not rows:
        return None
    last, since, sessions = rows[-1], rows[-1]["date"], 0
    for r in reversed(rows):
        if r["cell"] != last["cell"]:
            break
        since, sessions = r["date"], sessions + 1
    q = lambda v: format(Decimal(str(v)).quantize(_Q2, ROUND_HALF_UP), "f")  # noqa: E731
    return {"cell": last["cell"], "date": last["date"].isoformat(), "since": since.isoformat(), "sessions": sessions, "pe": q(last["pe"]), "median": q(last["median"]), "fast": q(last["fast"]), "slow": q(last["slow"])}


def cell_change(now: dict | None, told: str | None) -> str | None:
    """What a reminder should do with the cell: "first" to keep it silently, "tell" once a new one has held long enough (the cell turns about twelve times a year,
    about four of them last ten sessions), None otherwise."""
    if now is None or now["cell"] == told:
        return None
    if told is None:
        return "first"
    return "tell" if now["sessions"] >= SETTLED else None


def cell_record(rows: list[dict], closes: dict[date, float]) -> list[dict]:
    """For each cell: the sessions with a full year after them, in how many separate spells, the middle change of VN-Index and how often it rose."""
    days = sorted(closes)
    place, out = {d: i for i, d in enumerate(days)}, []
    for cell in CELLS:
        at = sorted(i for r in rows if r["cell"] == cell and (i := place.get(r["date"])) is not None and i + AFTER < len(days))
        moves = [closes[days[i + AFTER]] / closes[days[i]] - 1 for i in at]
        q = lambda v: format(Decimal(str(v)).quantize(_Q4, ROUND_HALF_UP), "f")  # noqa: E731
        out.append({"cell": cell, "sessions": len(at), "spells": sum(1 for k, i in enumerate(at) if k == 0 or i - at[k - 1] > APART),
                    "median": q(median(moves)) if moves else None, "up": q(sum(m > 0 for m in moves) / len(moves)) if moves else None})
    return out


def deploy_position(plan: DeployPlan | None, cell: str | None, *, cap: Decimal | None, held: Decimal) -> dict | None:
    return None if plan is None or cell is None or cap is None else share_position(getattr(plan, cell), cap=cap, held=held)


def share_position(percent: int, *, cap: Decimal, held: Decimal) -> dict:
    allowed = (cap * percent / 100).quantize(Decimal(1), ROUND_HALF_UP)
    whole = lambda v: format(v.quantize(Decimal(1), ROUND_HALF_UP), "f")  # noqa: E731
    return {"percent": percent, "allowed": whole(allowed), "room": whole(allowed - held) if held <= allowed else None, "over": whole(held - allowed) if held > allowed else None}
