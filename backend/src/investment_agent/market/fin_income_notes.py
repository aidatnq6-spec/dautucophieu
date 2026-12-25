"""Thuyết minh doanh thu tài chính từ kho toàn văn BCTC (owner, 23/12/2026; docs/superpowers/specs/2026-12-19-lai-ban-dau-tu-mot-lan-design.md).

A year whose Vietcap notes do not add up to VNDirect's financial income (Kiểm thuyết minh năm) loses its deposit and loan interest,
dividends and bond interest, and Lãi bán khoản đầu tư một lần lớn cannot be read. The audited annual statement kept whole (Kho toàn văn
BCTC, data/bctc-text) has the same note: its table is read, and its interest and dividend lines are taken only when its lines add up to
VNDirect's financial income, or its total is VNDirect's and Vietcap's interest and dividends equal either the lines taken (a scan misreading
another line) or that total less the other lines (a scan misreading one of the lines taken; owner, 25/12/2026).
The latest statement kept gives its own year and, from its prior-year column, the year before. Nothing estimated.
"""

import re
import unicodedata
from decimal import Decimal
from itertools import product
from pathlib import Path

from .statement_text import read_text

_AMOUNT = r"\(?\d{1,6}(?:[.,]\d{3,6})+\)?|-"  # a scan drops a dot inside a number: the digits are still the number
_ROW = re.compile(rf"^(?P<label>.*?)\s*(?P<a>{_AMOUNT})(?:\s+(?P<b>{_AMOUNT}))?(?:\s+\S{{1,3}})*\s*$")  # a scan leaves marks after the numbers
_HEAD = re.compile(r"(?i)doanh\s+th\w{1,2}\s+(?:t\w\s+)?ho\w{1,3}\s+đ\w{1,3}\s+t\w{1,3}\s+ch\w{1,3}")
_MARGIN = re.compile(r"^(?:\S{1,2}\s+)+(?=\S{3})")  # a scan's marks in the margin before the label
_TOTAL = re.compile(r"(?i)(?:^|\s)(?:t\w{1,2}ng(\s+c\w{1,3}ng)?|c\w{1,3}ng)(?:\s+\w{1,2})?\W*$")  # a scan's mark carried before "Tổng" stays before it
_END = re.compile(r"(?i)^\W*(?:\S{1,2}\s+)?trong\s+đ\w{1,2}\b|chi\s*ph[ií]\s*(?:ho\w{1,3}\s*đ\w{1,3}\s*)?t\w{1,3}\s*ch\w{1,3}")  # the next note
_HEADER = re.compile(r"(?i)\bVND\b|n[aă]m\s+(nay|tr\w{1,3}c|\d{4})|^\d{4}\s+\d{4}$")
# Matched on the label without its accents (_plain): a scan misreads them ("Lãi tiên gửi"), and a line missed is interest left out unsaid.
_INTEREST = re.compile(r"lai.*(t\w{1,3}n\s*g\w{1,2}i|cho\s*vay|trai\s*phi|ky\s*phi|tin\s*phi)")
_NOT_INTEREST = re.compile(r"cham|ty\s+gia|\bban\b|thanh\s+l|chuyen\s+nh")  # late payment, exchange, sales: not a deposit's
_DIVIDEND = re.compile(r"\bc\w{1,2}\s+tuc|loi\s+nhuan\s+d\w{1,3}c\s+chia")
_SALE = re.compile(r"lai\s+ban\b")  # selling dividend preference shares is not a dividend
# The other kinds of financial income seen in the notes kept (76 tables, 25/12/2026): a line of none of them may be a deposit line garbled
_OTHER = re.compile(r"t\w\s*gi\w|ngoai\s*t|\bban\b|cham|thanh\s*l|chuy\w+\s*nh|danh\s*gi|thoai\s*v|chung\s*khoan|chiet\s*kh|kh\wc\b|hop\s*(?:tac|nhat|dong)"
                    r"|h\w{1,2}htkd|phat\b|ung\s*tru|dau\s*t|hoan\s*nhap|mua|von\s*gop|co\s*phi|trai\s*phi|gia\s*tri|tai\s*chinh")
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


def _tables(pages: list[str], fin_income: Decimal | None = None):
    """(page, [(label, this year, prior year)], (total this year, total prior year)) for each financial income table found.
    A line with one figure has None for the prior year: the scan does not say whose it is (_adding_up). A line without words of its own is
    the total, whatever marks the scan left above it, when one of its figures is fin_income."""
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
                if {m["a"], m["b"] or "-"} == {"-"} and not _WORD.search(m["label"]):
                    continue  # a scan's marks, not a total of nothing
                own = m["label"]
                label, carry = f"{carry} {m['label']}".strip(), ""
                core = _MARGIN.sub("", label) if len(label) > 3 else ""
                row = (label, _amount(m["a"]), _amount(m["b"]) if m["b"] else None)
                if parts and (not _WORD.search(core) or _TOTAL.search(core) or (
                        fin_income is not None and not _WORD.search(own) and fin_income in row[1:])):
                    yield i + 1, parts, row[1:]
                    break
                parts.append(row)


def _plain(label: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", label.lower().replace("đ", "d")) if not unicodedata.combining(c))


def _received(label: str) -> bool:
    label = _plain(label)
    return bool((_INTEREST.search(label) and not _NOT_INTEREST.search(label))
                or (_DIVIDEND.search(label) and not _SALE.search(label)))


def _unnamed(label: str) -> bool:
    """Neither interest or dividends, nor another kind of financial income known (owner, 25/12/2026)."""
    return not _received(label) and not _OTHER.search(_plain(label))


MAX_SINGLES = 6  # lines with one figure, each tried in both years


def _readings(parts: list[tuple], column: int):
    """The column's figures: a line with one figure has it in this column or in the other one."""
    options = [(p[column],) if p[2] is not None else (p[1], Decimal(0)) for p in parts]
    if sum(len(o) > 1 for o in options) <= MAX_SINGLES:
        yield from product(*options)


def _only(found: set[Decimal]) -> Decimal | None:
    return found.pop() if len(found) == 1 else None


def fin_income_received(pages: list[str], fin_income: Decimal, *, column: int, vietcap: Decimal | None) -> dict | None:
    """Deposit, loan and bond interest and dividends of the column (1 this year, 2 the year before) of the note whose total is
    fin_income. "cong": the note's lines add up to fin_income (a printed total that differs is then the scan's misreading) and
    each line with a figure is of a known kind (_unnamed: the sum holds whatever a garbled line is). "vietcap": the
    total is fin_income and vietcap equals the lines taken, or the total less the other lines. Else None."""
    found = None
    for page, parts, totals in _tables(pages, fin_income):
        taken = [_received(p[0]) for p in parts]
        readings = [(sum((v for v, t in zip(values, taken) if t), Decimal(0)), sum((v for v, t in zip(values, taken) if not t), Decimal(0)))
                    for values in _readings(parts, column)]
        got = _only({mine for mine, others in readings if mine + others == fin_income})
        if got is not None and not any(p[column] != 0 and _unnamed(p[0]) for p in parts):
            return {"received": format(got, "f"), "trang": page, "cach": "cong"}
        if found is None and vietcap is not None and any(taken) and totals[column - 1] == fin_income and any(
                vietcap in (mine, fin_income - others) for mine, others in readings):
            found = {"received": format(vietcap, "f"), "trang": page, "cach": "vietcap"}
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


FISCAL_YEARS = 5  # the years Lãi bán khoản đầu tư một lần lớn reads: the latest and the four before


def fiscal_received(data_dir: Path, symbol: str, quarters: dict, notes: dict | None, kept: dict) -> tuple[dict, list[str]]:
    """Năm tài chính không kết thúc 31/12 (owner, 25/12/2026): for a company whose own year ends at another quarter's end, the interest and
    dividends of each of its latest years whose quarterly notes do not all agree with VNDirect (kept: checked_note_quarters), from the
    audited statement's note, set against VNDirect's four quarters of that year added up. CafeF files such a year under the year it ends
    in or the one before, so both names are tried: only the right column can equal the four quarters. Also the years still missing."""
    from ..valuation.statement_table import fiscal_quarters, fiscal_year_figures
    from .audit_opinions import stored_fiscal_year_end
    end = stored_fiscal_year_end(Path(data_dir), symbol)
    if not end or end["thang"] % 3 or (end["ngay"], end["thang"]) == (31, 12):
        return {}, []
    years = fiscal_year_figures(quarters, end)
    own, raw = fiscal_quarters(kept, end), fiscal_quarters((notes or {}).get("quarters") or {}, end)
    keys = ("fin_interest", "fin_dividends", "fin_bond_interest")
    out, missing = {}, []
    for y in sorted(years)[-FISCAL_YEARS:]:
        want, four = years[y].get("fin_income"), [f"{y}-Q{j}" for j in (1, 2, 3, 4)]
        if want is None or all(k in (own.get(p) or {}) for p in four for k in keys):
            continue
        parts = [(raw.get(p) or {}).get(k) for p in four for k in keys]
        vietcap = None if None in parts else sum((Decimal(v) for v in parts), Decimal(0))
        for nam, column in ((y, 1), (str(int(y) - 1), 1), (str(int(y) + 1), 2), (y, 2)):
            text = read_text(Path(data_dir), symbol, nam)
            got = fin_income_received(text.get("trang") or [], Decimal(want), column=column, vietcap=vietcap) if text else None
            if got:
                out[y] = {"received": got["received"], "nam": nam, "trang": got["trang"], "cach": got["cach"]}
                break
        else:
            missing.append(y)
    return out, missing


def _filed_before(data_dir: Path, symbol: str, end: dict) -> bool:
    """Whether CafeF files the company's year under the year before the one it ends in: the latest statement kept names the year's end of
    the year after its own name more often than that of its name."""
    text = read_text(Path(data_dir), symbol)
    if not text or not str(text.get("nam")).isdigit():
        return False
    nam, words = int(text["nam"]), unicodedata.normalize("NFC", " ".join(text.get("trang") or []))

    def named(year: int) -> int:
        return len(re.findall(rf"\b{end['ngay']}\s*(?:tháng|/)\s*0?{end['thang']}\s*(?:năm|/)\s*{year}\b", words))
    return named(nam + 1) > named(nam)


def text_note_for(data_dir: Path, symbol: str):
    """stored_fin_received of the ticker for build_record, when its own year ends on 31/12 as VNDirect's does; else None."""
    from .audit_opinions import stored_fiscal_year_end
    end = stored_fiscal_year_end(Path(data_dir), symbol)
    if not end or (end["ngay"], end["thang"]) != (31, 12):
        return None
    return lambda year, fin_income, vietcap: stored_fin_received(Path(data_dir), symbol, year, fin_income, vietcap)


def wanted_years(data_dir: Path, symbols: list[str]) -> dict[str, list[str]]:
    """Kho toàn văn năm cũ (owner, 23/12/2026): the years whose financial income notes were left out (notes_years_off) of each ticker
    whose own year ends on 31/12, for the whole statements to read (statement_text.sync_statement_texts); of another company, its own
    years still missing (notes_fiscal_off), by the name CafeF files them under (owner, 25/12/2026)."""
    import json

    from .audit_opinions import stored_fiscal_year_end
    out = {}
    for ma in symbols:
        path = Path(data_dir) / "fundamentals" / f"{ma}.json"
        if not re.fullmatch(r"[A-Z0-9]{3,10}", ma or "") or not path.is_file():
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        off = record.get("notes_years_off") or {}
        years = sorted((y for y, why in off.items() if "fin" in why), reverse=True)
        end = stored_fiscal_year_end(Path(data_dir), ma) if years else None
        if years and end and (end["ngay"], end["thang"]) == (31, 12):
            out[ma] = years
        elif missing := record.get("notes_fiscal_off"):
            end = end or stored_fiscal_year_end(Path(data_dir), ma)
            back = 1 if end and _filed_before(Path(data_dir), ma, end) else 0
            out[ma] = sorted((str(int(y) - back) for y in missing), reverse=True)
    return out
