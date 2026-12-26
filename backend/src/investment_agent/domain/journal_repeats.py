"""Identical lines of an imported journal: the old file may hold two orders that really were alike, or one order written twice. The app
cannot tell, so the owner marks each group; a group marked "repeat" counts once in Hậu kiểm quyết định. No line is ever removed."""

import hashlib

from investment_agent.domain.journal import JournalEntry

MARKS = ("real", "repeat")
FIELDS = ("asset", "ticker", "qty", "price", "total", "pnl")


def group_id(e: JournalEntry) -> str:
    said = " ".join(e.reason.split()).casefold()
    content = "|".join(str(x) for x in (e.created_on, e.kind, e.symbol, *((e.imported or {}).get(f) for f in FIELDS), said))
    return hashlib.sha256(content.encode()).hexdigest()[:24]


def _places(entries: list[JournalEntry]) -> dict[str, list[int]]:
    places: dict[str, list[int]] = {}
    for i, e in enumerate(entries):
        if e.imported:
            places.setdefault(group_id(e), []).append(i)
    return {g: at for g, at in places.items() if len(at) > 1}


def _mark(marks: dict, group: str, count: int) -> str | None:
    """A mark holds for the number of lines it was given for: a later import that adds one more asks again."""
    m = marks.get(group)
    return m["mark"] if m and m["count"] == count else None


def repeat_groups(entries: list[JournalEntry], marks: dict) -> list[dict]:
    """The groups of identical imported lines, newest first; `adjacent` when the file has them one after another."""
    out = []
    for g, at in _places(entries).items():
        e = entries[at[0]]
        out.append({"id": g, "on": e.created_on.isoformat(), "kind": e.kind, "symbol": e.symbol, "reason": e.reason, "count": len(at),
                    **{f: e.imported.get(f) for f in FIELDS}, "adjacent": at[-1] - at[0] == len(at) - 1, "mark": _mark(marks, g, len(at))})
    return sorted(out, key=lambda g: (g["on"], g["symbol"]), reverse=True)


def left_out(entries: list[JournalEntry], marks: dict) -> set[str]:
    """Entry ids beyond the first of each group marked "repeat"."""
    return {entries[i].entry_id for g, at in _places(entries).items() if _mark(marks, g, len(at)) == "repeat" for i in at[1:]}
