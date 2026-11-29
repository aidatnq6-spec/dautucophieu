"""Đọc giúp bảng kỳ hạn tiền thuê (owner, 29/11/2026; docs/superpowers/specs/2026-11-29-so-cam-ket-design.md): the minimum lease payments
of the commitment notes found in the statements read on this machine (market/indirect_notes.py), proposed for Sổ cam kết only when the
terms add up to the total printed with them, in the unit the note states. The first amount of a line is the period of the statement;
the owner checks and saves. Nothing is guessed: a table without a total, a unit or a sum that holds is named and left out."""

import re
from decimal import ROUND_HALF_UP, Decimal

from .filings import plain
from .indirect_notes import find_sections

UNITS = {"vnd": Decimal(1), "dong": Decimal(1), "trieu": Decimal(1_000_000)}
_TERMS = (("lt1", r"(duoi|trong vong|khong qua) ?(1|mot) ?nam|tu (1|mot) nam tro xuong"),
          ("1to5", r"(tu|tren) ?(1|mot) ?(nam)? ?(den|-|–) ?(5|nam) ?nam"),
          ("gt5", r"(tren|sau) ?(5|nam) ?nam"),
          ("total", r"^\s*(tong cong|tong|cong)[\s:.,]*\d"))  # a figure right after it: "Công ty đang thuê …" is not a total
_AMOUNT = re.compile(r"(?<![\d.,])\d{1,3}(?:\.\d{3})+(?![\d.,])")
_PAY = re.compile(r"di thue|dang thue|thanh toan|phai tra|tra trong tuong lai")
_RECV = re.compile(r"cho thue|thu duoc|phai thu|se thu")
_LEASE = re.compile(r"thue")
_UNIT = re.compile(r"\b(vnd|trieu dong|trieu|dong)\b")
BILLION = Decimal(1_000_000_000)
UNIT_LINE_MAX = 40


def _kind(context: list[str]) -> str | None:
    text = " ".join(context)
    pay, recv = bool(_PAY.search(text)), bool(_RECV.search(text))
    return "lease_pay" if pay and not recv else "lease_recv" if recv and not pay else None


def _schedules(text: str) -> list[dict]:
    """Each run of term lines (dưới 1 năm, 1–5 năm, trên 5 năm, tổng) with the words before it saying who pays, and the unit last
    stated above it; a term seen twice or a total ends the run."""
    out, current, unit, context = [], None, None, []
    for line in text.splitlines():
        folded = " ".join(plain(line).split())
        has_amount = bool(_AMOUNT.search(line))
        # "VND VND", "(Đơn vị tính: triệu đồng)" are short; a sentence with "hợp đồng" is not a unit line
        if not has_amount and len(folded) <= UNIT_LINE_MAX and "hop dong" not in folded and (u := _UNIT.search(folded)):
            unit = UNITS["trieu" if u.group(1).startswith("trieu") else u.group(1)]
            continue
        term = next((k for k, p in _TERMS if re.search(p, folded)), None)
        if term is None:
            if not has_amount:
                if current is not None:  # words after a run: the next table's lead-in
                    current, context = None, []
                context = (context + [folded])[-4:]
            continue
        if current is not None and term in current["terms"]:
            current = None
        if current is None:
            if not any(_LEASE.search(c) for c in context):
                continue  # not a lease table (a project's costs, say)
            current = {"kind": _kind(context), "unit": unit, "terms": {}, "lines": []}
            out.append(current)
            context = []
        amount = _AMOUNT.search(line)
        current["terms"][term] = amount.group(0) if amount else None
        current["lines"].append(line.strip())
        if term == "total":
            current = None
    return out


def _check(s: dict) -> tuple[dict | None, str | None]:
    if s["kind"] is None:
        return None, "không rõ là tiền thuê phải trả hay sẽ thu"
    if s["unit"] is None:
        return None, "không thấy đơn vị tính của bảng"
    if "total" not in s["terms"] or s["terms"]["total"] is None:
        return None, "bảng không có dòng tổng để đối chiếu"
    parts = {k: v for k, v in s["terms"].items() if k != "total"}
    if not parts or None in parts.values():
        return None, "có dòng kỳ hạn không đọc được số"
    values = {k: Decimal(v.replace(".", "")) for k, v in s["terms"].items()}
    added = sum((values[k] for k in parts), Decimal(0))
    if abs(added - values["total"]) > len(parts):
        return None, "các kỳ hạn không cộng ra tổng (có thể do lỗi nhận dạng chữ)"
    return {k: format((v * s["unit"] / BILLION).quantize(Decimal("0.001"), ROUND_HALF_UP).normalize(), "f") for k, v in values.items()}, None


def lease_proposals(records: list[dict]) -> list[dict]:
    """Per stored statement (newest first) with a commitment note: the lease schedules proposed, and those left out with why."""
    out = []
    for r in (r for r in records if r.get("loai") == "bctc"):
        proposed, left, unclear = [], [], 0
        for section in (s for s in find_sections(r.get("trang") or []) if s["topic"] == "commitments"):
            for s in _schedules(section["text"]):
                if not s["terms"]:
                    continue
                if s["kind"] is None:  # "thuê" near a table that says neither who pays nor who receives: likely not a lease table
                    unclear += 1
                    continue
                values, why = _check(s)
                item = {"kind": s["kind"], "pages": section["pages"], "lines": s["lines"]}
                (proposed if values else left).append({**item, "values": values} if values else {**item, "reason": why})
        if proposed or left or unclear:
            out.append({"id": r.get("id"), "tieu_de": r.get("tieu_de"), "ngay": r.get("ngay"), "source": r.get("nguon"),
                        "proposed": proposed, "left_out": left, "unclear": unclear})
    return out
