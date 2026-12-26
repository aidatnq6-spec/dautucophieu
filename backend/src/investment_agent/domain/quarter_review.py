"""Phiếu xem lại tỷ trọng hàng quý (My Portfolio buổi 2, mục 4.3; owner, 26/12/2026): one look a quarter, kept or changed, and what each change of Phân bổ mục tiêu
theo chu kỳ has earned since against keeping the mix before it. Weighs the targets, not what was really bought. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable

from .cycle_targets import LAYERS
from .thesis import _add_months

MAX_NOTES = 200
_Q4 = Decimal("0.0001")


def quarter_of(day: date) -> str:
    return f"{day.year}-Q{(day.month + 2) // 3}"


def reviewed(notes: list[dict], changes: list[dict], *, today: date) -> bool:
    """A note kept this quarter, or a change of the targets saved in it."""
    now = quarter_of(today)
    return any(n["quarter"] == now for n in notes) or any(quarter_of(date.fromisoformat(e["on"])) == now for e in changes)


def months_change(points: list[tuple[date, str]], *, today: date, months: int = 3) -> dict | None:
    """The latest value and its change since the last one on or before that many months ago; no change when none is stored so far back."""
    if not points:
        return None
    day, value = points[-1]
    earlier = [p for p in points if p[0] <= _add_months(today, -months)]
    return {"date": day.isoformat(), "value": value, "change": format((Decimal(value) - Decimal(earlier[-1][1])).quantize(Decimal("0.01")), "f") if earlier else None,
            "from": earlier[-1][0].isoformat() if earlier else None}


def change_effects(entries: list[dict], *, growth: Callable[[date, date], dict], today: date) -> list[dict]:
    """entries: Lý do đổi tỷ trọng, oldest first. Each one's mix for the phase of rates it was made in, after less before, times what each layer moved has grown until
    the next change of that phase or today. A layer whose share did not move plays no part, so it needs no figure."""
    out = []
    for i, e in enumerate(entries):
        start = date.fromisoformat(e["on"])
        row = {"id": e["id"], "on": e["on"], "why": e["reason"], "to": None, "days": None, "moved": [], "difference": None, "reason": None}
        out.append(row)
        change = next((c for c in e["changes"] if c["phase"] == e["phase"]), None)
        if change is None:
            row["reason"] = "other_phase"
            continue
        if change["before"] is None or change["after"] is None:
            row["reason"] = "first" if change["before"] is None else "cleared"
            continue
        end = min((date.fromisoformat(x["on"]) for x in entries[i + 1:] if any(c["phase"] == e["phase"] for c in x["changes"])), default=today)
        by = {k: d for k in LAYERS if (d := Decimal(change["after"][k]) - Decimal(change["before"][k]))}
        if end <= start:
            row["reason"] = "today"
            continue
        grown = growth(start, end)
        row.update(to=end.isoformat(), days=(end - start).days)
        moved = [{"id": k, "by": format(d.normalize(), "f"), "growth": grown.get(k)} for k, d in by.items()]
        row["moved"] = [{**m, "points": format((Decimal(m["by"]) / 100 * Decimal(m["growth"])).quantize(_Q4, ROUND_HALF_UP), "f") if m["growth"] is not None else None} for m in moved]
        if any(m["points"] is None for m in row["moved"]):
            row["reason"] = "no_price"
        else:
            row["difference"] = format(sum((Decimal(m["points"]) for m in row["moved"]), Decimal(0)), "f")
    return out
