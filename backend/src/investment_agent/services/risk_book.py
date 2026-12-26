"""Sổ rủi ro TARA: the owner's risks beside the lights of Vĩ mô, and the note when one asks for a new look. Personal data; never sent to a model."""

from datetime import date
from pathlib import Path

from investment_agent.domain.macro_signals import LEVEL_WORD, macro_signals
from investment_agent.domain.risk_book import CELL_NAME, Risk, book_rows, cell, reasons
from investment_agent.services.macro_signals import load_series
from investment_agent.services.records import read_version

RECORD, TOLD = ("settings", "risk_book"), ("settings", "risk_book_told")


def read_risks(repo, owner) -> tuple[list[Risk], int]:
    record = read_version(repo, owner, *RECORD, None)
    return ([Risk.model_validate(r) for r in record.payload.get("risks", [])], record.version) if record else ([], 0)


def read_lights(data_dir: Path, today: date) -> dict[str, dict]:
    return {s["id"]: s for s in macro_signals(load_series(data_dir), today=today)}


def risk_book_view(repo, owner, *, lights: dict[str, dict], today: date) -> dict:
    risks, version = read_risks(repo, owner)
    return {"version": version, "risks": book_rows(risks, lights=lights, today=today), "lights": [{"id": s["id"], "name": s["name"], "level": s["level"]} for s in lights.values()]}


def risk_remind_run(repo, owner, *, data_dir: Path, today: date, send, request_id: str) -> dict:
    """One note naming the risks to look at again, each reason told once and marked only once sent."""
    risks, _ = read_risks(repo, owner)
    if not risks:
        return {"due": 0, "sent": False}
    lights, record = read_lights(data_dir, today), read_version(repo, owner, *TOLD, None)
    told = record.payload.get("told", {}) if record else {}
    due = [(r, new) for r in risks if (new := [x for x in reasons(r, lights=lights, today=today) if x["key"] not in told.get(r.id, [])])]
    if not due:
        return {"due": 0, "sent": False}
    lines = ["Sổ rủi ro, nên chấm lại:"]
    for r, new in due:
        why = [f"đèn {x['name']} {LEVEL_WORD[x['before']] if x['before'] else 'chưa có số'} → {LEVEL_WORD[x['now']]}" if x["kind"] == "light" else f"đến ngày xem lại {date.fromisoformat(x['day']):%d/%m/%Y}" for x in new]
        lines.append(f"• {r.symbol + ': ' if r.symbol else ''}{r.name} (đang ở ô {CELL_NAME[cell(r)]}): {'; '.join(why)}." + (f" Bạn định: {r.action}" if r.action else ""))
    if not send("\n".join([*lines, "Ứng dụng không tự chấm thay bạn. Xem ở Vĩ mô, mục Sổ rủi ro."])):
        return {"due": len(due), "sent": False}
    alive = {r.id for r in risks}
    kept = {**{k: v for k, v in told.items() if k in alive}, **{r.id: [*told.get(r.id, []), *(x["key"] for x in new)][-20:] for r, new in due}}
    repo.write(owner, *TOLD, {"told": kept}, expected_version=record.version if record else 0, request_id=request_id)
    return {"due": len(due), "sent": True}
