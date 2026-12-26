"""Đổi tỷ trọng phải kèm lý do vĩ mô (spec 2026-12-26 quy trình danh mục): each change of Phân bổ mục tiêu theo chu kỳ keeps its reason and that day's macro
figures, and asks after six months whether the reason still holds. The owner answers; nothing here judges the reason."""

from datetime import date
from decimal import Decimal

from .cycle_targets import LAYERS
from .thesis import _add_months as add_months

PHASES = {"up": "lãi suất tăng", "down": "lãi suất giảm", "flat": "lãi suất đi ngang"}
REVIEW_MONTHS, MAX_ENTRIES, MAX_REASON = 6, 200, 1000


def _same(a: dict | None, b: dict | None) -> bool:
    return a is b if a is None or b is None else all(Decimal(a[k]) == Decimal(b[k]) for k in LAYERS)


def changes(before: dict, after: dict) -> list[dict]:
    return [{"phase": p, "before": before.get(p), "after": after.get(p)} for p in PHASES if not _same(before.get(p), after.get(p))]


def needs_reason(changed: list[dict]) -> bool:
    """A mix set for the first time may go without one; changing or clearing one may not."""
    return any(c["before"] is not None for c in changed)


def reason_states(entries: list[dict], *, today: date) -> list[dict]:
    """{id, status, due_on} in the order kept: waiting, due, no_longer (the owner said it no longer holds), replaced (every mix it set was changed again)."""
    out = []
    for i, e in enumerate(entries):
        later = {c["phase"] for x in entries[i + 1:] for c in x["changes"]}
        last = e["reviews"][-1] if e["reviews"] else None
        if last and not last["holds"]:
            status, due = "no_longer", None
        elif {c["phase"] for c in e["changes"]} <= later:
            status, due = "replaced", None
        else:
            due = add_months(date.fromisoformat(last["on"] if last else e["on"]), REVIEW_MONTHS)
            status = "due" if today >= due else "waiting"
        out.append({"id": e["id"], "status": status, "due_on": due.isoformat() if due else None})
    return out
