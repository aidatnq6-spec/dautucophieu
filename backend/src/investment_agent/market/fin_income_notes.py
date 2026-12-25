"""Thuyết minh doanh thu tài chính từ kho toàn văn BCTC (owner, 23/12/2026; docs/superpowers/specs/2026-12-19-lai-ban-dau-tu-mot-lan-design.md).

A year whose Vietcap notes do not add up to VNDirect's financial income (Kiểm thuyết minh năm) loses its deposit and loan interest,
dividends and bond interest, and Lãi bán khoản đầu tư một lần lớn cannot be read. The audited annual statement kept whole (Kho toàn văn
BCTC, data/bctc-text) has the same note: its table is read, and its interest and dividend lines are taken only when the table's total is
VNDirect's financial income and either its lines add up to that total or the lines taken equal Vietcap's (a scan misreading another line).
The latest statement kept gives its own year and, from its prior-year column, the year before. Nothing estimated.
"""

import re
import unicodedata
from decimal import Decimal
from pathlib import Path

from .statement_text import read_text

_AMOUNT = r"\(?\d{1,6}(?:[.,]\d{3,6})+\)?|-"  # a scan drops a dot inside a number: the digits are still the number
_ROW = re.compile(rf"^(?P<label>.*?)\s*(?P<a>{_AMOUNT})(?:\s+(?P<b>{_AMOUNT}))?(?:\s+\S{{1,3}})*\s*$")  # a scan leaves marks after the numbers
_HEAD = re.compile(r"(?i)doanh\s+th\w{1,2}\s+(?:t\w\s+)?ho\w{1,3}\s+đ\w{1,3}\s+t\w{1,3}\s+ch\w{1,3}")
_MARGIN = re.compile(r"^(?:\S{1,2}\s+)+(?=\S{3})")  # a scan's marks in the margin before the label
_TOTAL = re.compile(r"(?i)(?:^|\s)(?:t\w{1,2}ng(\s+c\w{1,3}ng)?|c\w{1,3}ng)(?:\s+\w{1,2})?\W*$")  # a scan's mark carried before "Tổng" stays before it
_END = re.compile(r"(?i)^\W*(?:\S{1,2}\s+)?trong\s+đ\w{1,2}\b|chi\s*ph[ií]\s*(?:ho\w{1,3}\s*đ\w{1,3}\s*)?t\w{1,3}\s*ch\w{1,3}")  # the next note
_HEADER = re.compile(r"(?i)\bVND\b|n[aă]m\s+(nay|tr\w{1,3}c|\d{4})|^\d{4}\s+\d{4}$")
_INTEREST = re.compile(r"(?i)l[aã]i.*(ti[eềễ]n\s+g[uửữ]i|cho\s+vay|tr[aá]i\s+phi|k[yỳ]\s+phi|t[ií]n\s+phi)")
_NOT_INTEREST = re.compile(r"(?i)ch[aậ]m|t[yỷ]\s+gi[aá]|b[aá]n|thanh\s+l|chuy[eể]n\s+nh")  # late payment, exchange, sales: not a deposit's
_DIVIDEND = re.compile(r"(?i)\bc\w{1,2}\s+t[uứ]c|l[oợ]i\s+nhu[aậ]n\s+đ\w{1,3}c\s+chia")
_WORD = re.compile(r"[a-zà-ỹ]{3}", re.I)


_PIECE = r"\d{1,6}(?:[.,]\d{3,6})+"
_RUN = re.compile(rf"(?<![\d.,(]){_PIECE}(?:\s+{_PIECE})+(?![\d.,)])")
_BRACKET = re.compile(r"(?<=[.,])[\d\]]*\][\d\]]*(?![\d.,])")


def _bracket(m: re.Match) -> str:
    """A 1 read as "]" or as "]1": the one reading that leaves a group of three digits, else as scanned."""
    fits = {s for s in (m[0].replace("]", ""), m[0].replace("]", "1")) if len(s) == 3}
    return fits.pop() if len(fits) == 1 else m[0]


def _run(m: re.Match) -> str:
    """Numbers split where the scan read a dot as a space, joined when only one way gives the two columns (or the single one)."""
    pieces = m[0].split()
    if len(pieces) == 2 and not pieces[1].startswith("0"):
        return m[0]
    fits = []
    for cut in range(1, len(pieces) + 1):
        columns = [c for c in (pieces[:cut], pieces[cut:]) if c]
        joins = [(a, b) for c in columns for a, b in zip(c, c[1:])]
        if not any(c[0].startswith("0") for c in columns) and all(
                len(re.split(r"[.,]", a)[-1]) % 3 == 0 and len(re.split(r"[.,]", b)[0]) % 3 == 0 for a, b in joins):
            fits.append(" ".join(".".join(c) for c in columns))
    if len(pieces) > 2:
        fits = [f for f in fits if " " in f]  # a note has two columns
    return fits[0] if len(fits) == 1 else m[0]


def _mend(line: str) -> str:
    return _RUN.sub(_run, _BRACKET.sub(_bracket, line))


def _amount(s: str) -> Decimal:
    if s == "-":
        return Decimal(0)
    v = Decimal(re.sub(r"\D", "", s))
    return -v if s.startswith("(") else v


def _tables(pages: list[str]):
    """(page, [(label, this year, prior year)], (total this year, total prior year)) for each financial income table found."""
    for i, page in enumerate(pages):
        lines = unicodedata.normalize("NFC", page).replace("\r", "").split("\n")
        for j, head in enumerate(lines):
            head = head.strip()
            if len(head) > 80 or not _HEAD.search(head) or _ROW.match(head) or (
                    re.match(r"^[a-zà-ỹ]{2,}\s", head) and not re.match(r"(?i)^doanh", head)):  # a sentence that names it, not a heading
                continue
            parts, carry = [], ""
            for line in lines[j + 1:j + 30]:
                s = _mend(line.strip())
                if _END.search(s):  # the total lost by the scan: the lines must then add up to VNDirect's (fin_income_received)
                    if parts:
                        yield i + 1, parts, (None, None)
                    break
                m = _ROW.match(s) if s else None
                if not m:
                    if s and not _HEADER.search(s) and _WORD.search(s):
                        carry = f"{carry} {s}".strip()  # a label carried over two lines
                    continue
                label, carry = f"{carry} {m['label']}".strip(), ""
                core = _MARGIN.sub("", label) if len(label) > 3 else ""
                row = (label, _amount(m["a"]), _amount(m["b"]) if m["b"] else None)
                if parts and (not _WORD.search(core) or _TOTAL.search(core)):
                    yield i + 1, parts, row[1:]
                    break
                parts.append(row)


def _received(label: str) -> bool:
    return bool((_INTEREST.search(label) and not _NOT_INTEREST.search(label)) or _DIVIDEND.search(label))


def fin_income_received(pages: list[str], fin_income: Decimal, *, column: int, vietcap: Decimal | None) -> dict | None:
    """Deposit, loan and bond interest and dividends of the column (1 this year, 2 the year before) of the note whose total is
    fin_income: "cong" when the note's lines add up to it, "vietcap" when they do not but the lines taken equal vietcap; else None."""
    found = None
    for page, parts, totals in _tables(pages):
        if any(p[column] is None for p in parts):
            continue
        got = sum((p[column] for p in parts if _received(p[0])), Decimal(0))
        if totals[column - 1] is None and sum(p[column] for p in parts) == fin_income:
            return {"received": format(got, "f"), "trang": page, "cach": "cong"}
        if totals[column - 1] != fin_income:
            continue
        if sum(p[column] for p in parts) == fin_income:
            return {"received": format(got, "f"), "trang": page, "cach": "cong"}
        if found is None and vietcap is not None and got == vietcap:
            found = {"received": format(got, "f"), "trang": page, "cach": "vietcap"}
    return found


def stored_fin_received(data_dir: Path, symbol: str, year: str, fin_income: str, vietcap: str | None) -> dict | None:
    """fin_income_received of the year's own statement kept, else of the prior-year column of the next year's; with the file's year."""
    for nam, column in ((year, 1), (str(int(year) + 1), 2)):
        text = read_text(Path(data_dir), symbol, nam)
        if not text:
            continue
        got = fin_income_received(text.get("trang") or [], Decimal(fin_income), column=column,
                                  vietcap=Decimal(vietcap) if vietcap is not None else None)
        if got:
            return {"received": got["received"], "nam": nam, "trang": got["trang"], "cach": got["cach"]}
    return None


def text_note_for(data_dir: Path, symbol: str):
    """stored_fin_received of the ticker for build_record, when its own year ends on 31/12 as VNDirect's does; else None."""
    from .audit_opinions import stored_fiscal_year_end
    end = stored_fiscal_year_end(Path(data_dir), symbol)
    if not end or (end["ngay"], end["thang"]) != (31, 12):
        return None
    return lambda year, fin_income, vietcap: stored_fin_received(Path(data_dir), symbol, year, fin_income, vietcap)


def wanted_years(data_dir: Path, symbols: list[str]) -> dict[str, list[str]]:
    """Kho toàn văn năm cũ (owner, 23/12/2026): the years whose financial income notes were left out (notes_years_off) of each ticker
    whose own year ends on 31/12, for the whole statements to read (statement_text.sync_statement_texts)."""
    import json

    from .audit_opinions import stored_fiscal_year_end
    out = {}
    for ma in symbols:
        path = Path(data_dir) / "fundamentals" / f"{ma}.json"
        if not re.fullmatch(r"[A-Z0-9]{3,10}", ma or "") or not path.is_file():
            continue
        off = json.loads(path.read_text(encoding="utf-8")).get("notes_years_off") or {}
        years = sorted((y for y, why in off.items() if "fin" in why), reverse=True)
        end = stored_fiscal_year_end(Path(data_dir), ma) if years else None
        if years and end and (end["ngay"], end["thang"]) == (31, 12):
            out[ma] = years
    return out
