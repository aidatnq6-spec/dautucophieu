"""Lượt xem hằng tháng (My Portfolio, owner 26/12/2026): what the lesson's tools found, in one list for one sitting a month. A line ticked stays ticked for the month only while what it
found is the same; closing the month keeps what was still open. Pure: no I/O."""

from datetime import date
from typing import Annotated, Literal

from pydantic import Field

from .models import ContractModel

KEPT = 36
ORDER = {"todo": 0, "error": 1, "setup": 2, "ok": 3}


class Round(ContractModel):
    month: Annotated[str, Field(pattern=r"^\d{4}-\d{2}$")]
    ticks: dict[str, str] = {}      # check id → the finding it was ticked for
    note: Annotated[str, Field(max_length=2000)] = ""
    closed_on: date | None = None
    left: list[str] = []            # names of the lines still open when it was closed


class Action(ContractModel):
    action: Literal["tick", "untick", "close", "reopen"]
    id: Annotated[str, Field(max_length=40)] = ""
    key: Annotated[str, Field(max_length=2000)] = ""
    note: Annotated[str, Field(max_length=2000)] = ""


def check(id: str, name: str, href: str, status: str, text: str, key: str = "") -> dict:
    return {"id": id, "name": name, "href": href, "status": status, "text": text, "key": key}


def month_of(today: date) -> str:
    return f"{today:%Y-%m}"


def marked(checks: list[dict], current: Round | None) -> list[dict]:
    """The lines needing a look first, each with whether it was ticked for the very finding it shows."""
    ticks = current.ticks if current else {}
    return sorted(({**c, "ticked": c["status"] == "todo" and ticks.get(c["id"]) == c["key"]} for c in checks), key=lambda c: ORDER[c["status"]])


def acted(rounds: list[Round], do: Action, checks: list[dict], *, today: date) -> list[Round]:
    """The rounds after one action on this month's; ValueError for a line that is not there, or that changed since the owner saw it."""
    month = month_of(today)
    now = next((r for r in rounds if r.month == month), None) or Round(month=month)
    if do.action in ("tick", "untick"):
        ticks = {k: v for k, v in now.ticks.items() if k != do.id}
        if do.action == "tick":
            if not any(c["id"] == do.id and c["status"] == "todo" and c["key"] == do.key for c in checks):
                raise ValueError("changed")
            ticks[do.id] = do.key
        now = now.model_copy(update={"ticks": ticks})
    elif do.action == "close":
        now = now.model_copy(update={"closed_on": today, "note": do.note.strip(), "left": [c["name"] for c in marked(checks, now) if c["status"] in ("todo", "error") and not c["ticked"]]})
    else:
        now = now.model_copy(update={"closed_on": None, "left": []})
    return sorted([*(r for r in rounds if r.month != month), now], key=lambda r: r.month)[-KEPT:]
