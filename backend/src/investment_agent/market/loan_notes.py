"""Cho vay theo thuyết minh BCTC (owner, 29/12/2026; docs/superpowers/specs/2026-12-29-cho-vay-thuyet-minh-design.md): from 2026 (Thông tư 99)
the loans sit inside "Đầu tư nắm giữ đến ngày đáo hạn" and VNDirect does not split them out; the company's own note still does. A loan line of
that note is taken only when the lines of its table add up, to the unit, to the balance sheet's line (123 short term, 265 long term); otherwise
the figure is missing with the reason. Read from data/filings/ when viewed; never written into VNDirect's lines nor joined to their series:
companies now count more in this line (accrued interest, for one), so only one note's own two columns are compared."""

import re
from itertools import combinations
from pathlib import Path
from statistics import median

from .filings import FilingStore, is_parent_only, plain

SINCE = "2026-04"  # the first statements on the new form come out in April 2026
FRONT = 16  # the balance sheet is within these pages
WINDOW, MAX_STATES = 24, 200_000
_NUMBER = r"\(?\d{1,6}(?:[.,]{1,2}\d{3})+\)?"
_AMOUNT = re.compile(_NUMBER)
_CELL = re.compile(_NUMBER + r"|(?<![^\s|])[-–—](?![^\s|.])")
_LOAN = re.compile(r"[^a-z]*(?:cac khoan |phai thu (?:ve )?)?cho ?vay\b(?!.*(?:ngan hang|chi phi|nhan no))")
_TOTAL = re.compile(r"[^a-z]*(?:t\w{1,4} ?[cg]\w?ng|cong)\b(?! ty)")  # "TỔNG CỘNG", the OCR's "TỎNG GỘNG", "Cộng"; not "Công ty"
_SIDE = re.compile(r"[^a-z]*(?:[a-z][.)] ?)?(ngan|dai) ?han\b")  # "Ngắn hạn", "a. Ngắn hạn", "- Dài hạn" at the head of a part of the table
_BALANCE_PAGE = re.compile(r"\b1[123]1\b|\b2[126]\d\b|tai san")
_QUARTER = re.compile(r"quy (\d|iv|i{1,3})\b\D*(20\d\d)")
_RISK = re.compile(r"\b(?:den|tren) 0?5 nam\b")  # the liquidity table by maturity, whose "Các khoản cho vay" are the instruments' classes
_MOVED = re.compile(r"phaithu(?:ngan|dai)hankhac")  # the table of balance-sheet lines restated for the new form names the lines beside it
_HALF, _YEAR = re.compile(r"(?:ban nien|6 thang)\D*(20\d\d)"), re.compile(r"\bnam (20\d\d)")
_ROMAN = {"i": "1", "ii": "2", "iii": "3", "iv": "4"}
SIDES, COLUMNS = ("ngan", "dai"), ("cuoi", "dau")


def _value(text: str) -> int:
    digits = re.sub(r"\D", "", text)
    return (-1 if text[0] == "(" else 1) * int(digits) if digits else 0


def _amounts(line: str) -> list[int]:
    return [_value(m) for m in _AMOUNT.findall(line)]


def _cells(line: str) -> list[int | None]:
    """The figures of a line in order, None for a printed dash; a bullet before the label is not a cell."""
    return [None if len(m) == 1 else _value(m) for m in _CELL.findall(re.sub(r"^\W+(?=[^\W\d])", "", line))]


def _words(line: str) -> str:
    """The folded line without its amounts: a code (123, 265) is never looked for inside a figure."""
    return _AMOUNT.sub(" ", plain(line))


def _tight(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text)


def _anchors(front: list[str]) -> dict:
    """{"ngan"/"dai": {"cuoi"/"dau": {"goc": {amounts}, "du_phong": {amounts}}}} of the balance sheet's own lines."""
    out = {s: {c: {"goc": set(), "du_phong": set()} for c in COLUMNS} for s in SIDES}
    for page in front:
        if not _BALANCE_PAGE.search(_words(page)):
            continue
        lines = [ln for ln in page.split("\n") if ln.strip()]
        for k, line in enumerate(lines):
            start = _tight(plain(line))
            if "namgiu" not in start:
                continue
            cells: list = []
            label, codes = "", ""
            for j, more in enumerate(lines[k:k + 3]):
                text = _tight(plain(more))
                if j and ("namgiu" in text or (cells and _amounts(more))):
                    break
                label, codes = label + text, f"{codes} {_words(more)}"
                if not cells and _amounts(more):
                    cells = _cells(more)
                if cells and "daohan" in label:
                    break
            values = [v for v in cells if v is not None]
            if "daohan" not in label or not values:
                continue
            side = "dai" if "daihan" in label or re.search(r"\b26\d\b", codes) else "ngan"
            kind = "du_phong" if "duphong" in label else "goc"
            pair = [abs(v or 0) for v in cells[:2]] if len(cells) >= 2 else [abs(values[0])]
            for column, v in zip(COLUMNS, pair, strict=False):
                out[side][column][kind].add(v)
    return out


def _reach(values: list[int], total: int) -> bool:
    if total == 0:
        return True
    seen = {0}
    for v in values:
        seen |= {a + v for a in seen if a + v <= total}
        if total in seen:
            return True
        if len(seen) > MAX_STATES:
            return False
    return False


def _pick(cells: list, column: str, net: int | None, by_position: bool) -> int | None:
    """The cost of the period (net None), or its recoverable amount at position `net` of the period's cells."""
    if by_position:
        if len(cells) < 2 or len(cells) % 2:
            return None
        half = len(cells) // 2
        if net is not None and net >= half:
            return None
        v = cells[(half if column == "dau" else 0) + (net or 0)]
        return 0 if v is None else v
    found = [v for v in cells if v is not None and v > 0]
    if net is None:
        return (found[0] if column == "cuoi" else found[len(found) // 2] if len(found) > 1 else None) if found else None
    return (found[1] if column == "cuoi" else found[-1]) if len(found) == 4 else None


def _rows(page: str) -> list[dict]:
    """The page's lines with their figures; a label wrapped over two lines is joined to the line that carries them (it goes on in lower case
    or in brackets: a capital starts another line, the first borrower under a heading without figures)."""
    rows: list[dict] = []
    lines = [ln for ln in page.split("\n") if ln.strip()]
    for k, line in enumerate(lines):
        text = plain(line).strip()
        rows.append({"nhan": line.strip(), "chu": text, "o": _cells(line), "vay": bool(_LOAN.match(text))})
        cells = [v for v in rows[-1]["o"] if v]
        if len(rows[-1]["o"]) <= 3 and any(-v in cells for v in cells):
            rows[-1]["vay"] = False  # "20.000 (20.000) -": the line moved away in a table of restated lines
        before = rows[-2] if k else None
        if before and before["vay"] and not any(before["o"]) and any(rows[-1]["o"]) and (rows[-1]["nhan"][0].islower() or rows[-1]["nhan"][0] == "(") \
                and not rows[-1]["vay"] and not _TOTAL.match(text):
            rows[-1].update(nhan=f"{before['nhan']} {rows[-1]['nhan']}", chu=f"{before['chu']} {text}", vay=True)
            before.update(vay=False)
    return rows


def _table(rows: list[dict], k: int, total: int, value) -> tuple[list[int], bool]:
    """The rows of the table that loan row k is in, up to a total or a heading that carries the total; and whether k sits under "Trong đó"
    after the table's total."""
    inside, last = [k], None
    for j in range(k - 1, max(-1, k - WINDOW), -1):
        if "trong do" in rows[j]["chu"]:
            last = j
        if (value(rows[j]) == total and total > 0) or _TOTAL.match(rows[j]["chu"]):
            # a total above the line is the head of its table, unless "Trong đó" comes straight after it: then it is the end of the real table
            return inside, last is not None and not any(_amounts(rows[i]["nhan"]) for i in range(j + 1, last))
        inside.append(j)
    for j in range(k + 1, min(len(rows), k + WINDOW)):
        if (value(rows[j]) == total and total > 0) or _TOTAL.match(rows[j]["chu"]):
            break
        inside.append(j)
    return sorted(inside), False


def _below(rows: list[dict], k: int) -> list[int]:
    out = []
    for j in range(k + 1, min(len(rows), k + WINDOW)):
        if _TOTAL.match(rows[j]["chu"]) or "trong do" in rows[j]["chu"]:
            break
        out.append(j)
    return out


def _side(rows: list[dict], k: int) -> str | None:
    """The part a loan line is in: what its own label says, else the nearest heading above it; None when neither names one."""
    if m := re.search(r"\b(ngan|dai) han\b", rows[k]["chu"]):
        return m[1]
    return next((m[1] for j in range(k - 1, -1, -1) if (m := _SIDE.match(rows[j]["chu"]))), None)


def _solve(rows: list[dict], side: str, total: int, value) -> tuple[int, list[dict]] | None:
    """The loan lines that, with other lines of their table, make up the total. None when none do, or when two readings differ."""
    found: dict[int, list[dict]] = {}
    seen: set[tuple] = set()
    for k in [i for i, r in enumerate(rows) if r["vay"]]:
        if _side(rows, k) not in (None, side):
            continue
        inside, under = _table(rows, k, total, value)
        if under:
            continue
        inside = sorted({*inside, *_below(rows, k)})
        if tuple(inside) in seen:
            continue
        seen.add(tuple(inside))
        if any(rows[i]["vay"] and not rows[i]["o"] and any(rows[i + 1]["o"]) for i in inside if i + 1 < len(rows) and _side(rows, i) in (None, side)):
            continue  # a loan heading whose figures are its borrowers' below: the other loan lines alone would be too little
        loans = [(i, v) for i in inside if rows[i]["vay"] and _side(rows, i) in (None, side) and (v := value(rows[i])) is not None and v >= 0][:7]
        rest = [v for i in inside if not rows[i]["vay"] and (v := value(rows[i])) is not None and 0 < v <= total and v != total]
        if not loans:
            continue
        largest = max(v for _, v in loans)
        if largest == 0 and any(value(rows[j]) == total for j in range(max(0, inside[0] - 1), min(len(rows), inside[-1] + 2))):
            found.setdefault(0, [{"nhan": _label(rows[i]["nhan"]), "so": 0} for i, _ in loans])  # printed "-" beside a line that is the total
            continue
        for size in range(len(loans), 0, -1):
            hits = [c for c in combinations(loans, size) if largest in [v for _, v in c] and _reach(rest, total - sum(v for _, v in c))
                    and not all("ben lien quan" in rows[i]["chu"] for i, _ in c)]
            if hits:
                for c in hits:
                    found.setdefault(sum(v for _, v in c), [{"nhan": _label(rows[i]["nhan"]), "so": v} for i, v in c])
                break
    return next(iter(found.items())) if len(found) == 1 else None


def _label(line: str) -> str:
    """The line's own words, without its figures."""
    cut = re.sub(r"\s+", " ", _AMOUNT.sub(" ", line)).strip()
    return re.sub(r"(?:\s(?:[^\w\s]+|[^\W\d]))+$", "", cut).strip(" +-–—|.:")


def _unit(pages: list[str]) -> int | None:
    """1, or a thousand or a million đồng when the statement says so: total assets of a listed company never read that small. The middle figure decides:
    one number the OCR ran together does not."""
    values = [abs(v) for p in pages[:FRONT] if _BALANCE_PAGE.search(_words(p)) for v in _amounts(p)]
    if values and median(values) >= 3 * 10**8:
        return 1
    text = _tight(plain(" ".join(pages[:FRONT])))
    return 10**6 if "trieuvnd" in text or "trieudong" in text else 10**3 if "nghindong" in text or "ngandong" in text or "nghinvnd" in text or "nganvnd" in text else None


def _old_form(front: list[str]) -> bool:
    """The balance sheet still has its own line for loans (135, 215 before Thông tư 99); a table of restated lines puts them in brackets."""
    for page in front:
        text = plain(page)
        if re.search(r"\b131\b", text) or re.search(r"\b21\d\b", text):
            for line in text.split("\n"):
                if "ve cho vay" in line and re.search(r"\b(?:135|215)\b", _words(line)) and "(" not in line and _amounts(line):
                    return True
    return False


def _cell(notes: list[tuple[int, list[dict]]], anchors: dict, side: str, column: str, unit: int) -> dict:
    a = anchors[side][column]
    costs = {t for t in a["goc"] if t > 0}
    if not costs:
        return {"ly_do": "dong_gach" if a["goc"] else "khong_dong"}
    nets = {t - p for t in costs for p in a["du_phong"] if 0 < p < t}
    for totals, positions in ((costs, (None,)), (nets, (1, 2))):  # the cost column first; the recoverable one only when it does not add up
        found: dict[int, tuple[int, list[dict]]] = {}
        for number, rows in notes:
            for total in totals:
                for net in positions:
                    for by_position in (True, False):
                        got = _solve(rows, side, total, lambda r, n=net, b=by_position: _pick(r["o"], column, n, b))
                        if got:
                            found.setdefault(got[0], (number, got[1]))
        if len(found) > 1:
            return {"ly_do": "khong_khop"}
        if found:
            so, (number, lines) = next(iter(found.items()))
            return {"so": str(so * unit), "sau_du_phong": totals is nets, "gach": so == 0, "trang": number,
                    "dong": [{"nhan": d["nhan"], "so": str(d["so"] * unit)} for d in lines]}
    loans = [r["chu"] for _, rows in notes for k, r in enumerate(rows) if r["vay"] and _side(rows, k) in (None, side)
             and any(any(x["o"]) for x in rows[k:k + 2])]  # with its own figures, or a heading over the borrowers'
    if not loans:
        return {"ly_do": "khong_thay"}
    return {"ly_do": "ben_lien_quan" if all("ben lien quan" in c for c in loans) else "khong_khop"}


def read_loans(pages: list[str]) -> dict:
    """{"ngan", "dai": {"cuoi", "dau", "thay_doi"}} of one statement, in đồng; a side's figure is {"so", "sau_du_phong", "gach", "trang", "dong"}
    or {"ly_do"}: mau_cu, khong_dong, dong_gach, khong_thay, ben_lien_quan, khong_khop."""
    front, unit = pages[:FRONT], _unit(pages)
    if _old_form(front):
        return {s: {**{c: {"ly_do": "mau_cu"} for c in COLUMNS}, "thay_doi": None} for s in SIDES}
    anchors = _anchors(front)
    notes = []
    for number, page in enumerate(pages, start=1):
        tight = _tight(plain(page))
        # the note itself (its heading may be on the page before), not the liquidity table
        above = _tight(plain(pages[number - 2])) if number > 1 else ""
        if number > 6 and "namgiu" in above + tight and "daohan" in above + tight and not _RISK.search(plain(page)) \
                and not ("phaithuvechovay" in tight and _MOVED.search(tight)):
            rows = _rows(page)
            if any(r["vay"] for r in rows):
                notes.append((number, rows))
    out = {}
    for side in SIDES:
        cells = {c: _cell(notes, anchors, side, c, unit) if unit else {"ly_do": "khong_khop"} for c in COLUMNS}
        now, before = cells["cuoi"], cells["dau"]
        same = "so" in now and "so" in before and now["sau_du_phong"] == before["sau_du_phong"]
        out[side] = {**cells, "thay_doi": str(int(now["so"]) - int(before["so"])) if same else None}
    return out


def _period(title: str) -> tuple[str, str] | None:
    """("2026-2", "Quý 2/2026") as the title names it (a company's own financial year); None for one that names none."""
    text = plain(title).replace(".", " ")
    if m := _QUARTER.search(text):
        n = _ROMAN.get(m[1], m[1])
        return f"{m[2]}-{n}", f"Quý {n}/{m[2]}"
    if m := _HALF.search(text):
        return f"{m[1]}-2", f"Quý 2/{m[1]}"
    if m := _YEAR.search(text):
        return f"{m[1]}-5", f"Năm {m[1]}"
    return None


def _has_figure(read: dict) -> bool:
    return any("so" in read[s][c] for s in SIDES for c in COLUMNS)


def loan_view(data_dir: Path, symbol: str) -> dict:
    """{"thieu": True} without a stored statement from 2026, else {"ky": [...]} newest first: each period's reviewed or audited statement, or the
    company's own when that one does not read (thay_ban_soat_xet)."""
    docs: dict[str, list[dict]] = {}
    records = [r for r in FilingStore(Path(data_dir) / "filings").records(symbol)
               if r.get("loai") == "bctc" and (r.get("ngay") or "") >= SINCE and len(r.get("trang") or []) > 6 and not is_parent_only(r.get("tieu_de") or "")]
    whole = [r for r in records if "hop nhat" in plain(r["tieu_de"])]
    for r in whole or records:
        title = plain(r["tieu_de"])
        period = _period(r["tieu_de"])
        if period and period[0] >= "2026" and "giai trinh ch" not in title and "bctc me" not in title:
            docs.setdefault(period[0], []).append({**r, "ten_ky": period[1], "soat_xet": any(k in title for k in ("soat xet", "kiem toan"))})
    out = []
    for key in sorted(docs, reverse=True):
        kept = sorted(docs[key], key=lambda r: not r["soat_xet"])
        first = None
        for r in kept:
            read = read_loans(r["trang"])
            first = first or (r, read)
            if _has_figure(read):
                break
        else:
            r, read = first
        out.append({"ky": r["ten_ky"], "ngay": r.get("ngay"), "tieu_de": r["tieu_de"], "nguon": r.get("nguon"), "soat_xet": r["soat_xet"],
                    "thay_ban_soat_xet": kept[0]["soat_xet"] and not r["soat_xet"], **read})
    return {"thieu": not out, "ky": out}


LINE = {"ngan": "123", "dai": "265"}
WHY = {  # the words of the page (loan-notes.tsx) for a figure not taken
    "mau_cu": "báo cáo còn theo mẫu cũ, có dòng cho vay riêng trên bảng cân đối",
    "khong_dong": "không đọc được dòng {line} (đầu tư nắm giữ đến ngày đáo hạn) trên bảng cân đối, hoặc công ty không có dòng này",
    "dong_gach": "bảng cân đối ghi “-” ở dòng {line} (đầu tư nắm giữ đến ngày đáo hạn)",
    "khong_thay": "không thấy dòng cho vay trong thuyết minh (không có nghĩa là không cho vay)",
    "ben_lien_quan": "chỉ thấy phần cho bên liên quan vay, không có tổng",
    "khong_khop": "các dòng đọc được không cộng khớp bảng cân đối",
}
TOLD = 4  # periods the public tool gives


def why(reason: str, side: str) -> str:
    return WHY[reason].format(line=LINE[side])


def told_loans(data_dir: Path, symbol: str) -> dict:
    """loan_view for Claude (owner, 29/12/2026): the newest periods, each missing figure with its reason in words."""
    view = loan_view(data_dir, symbol)
    if view["thieu"]:
        return {"thieu": True, "ly_do": "Chưa có báo cáo tài chính từ 2026 trong kho để đọc khoản cho vay."}

    def side(read: dict, name: str) -> dict:
        cell = lambda c: {"thieu": True, "ly_do": why(c["ly_do"], name)} if "ly_do" in c else c  # noqa: E731
        return {"dau_nam": cell(read["dau"]), "cuoi_ky": cell(read["cuoi"]), "thay_doi": read["thay_doi"]}

    return {"thieu": False, "ky": [{**{k: v for k, v in p.items() if k not in SIDES}, "ngan_han": side(p["ngan"], "ngan"), "dai_han": side(p["dai"], "dai")} for p in view["ky"][:TOLD]],
            "luu_y": f"Khoản cho vay (đồng) máy đọc từ thuyết minh Đầu tư nắm giữ đến ngày đáo hạn của chính công ty (thường là bản quét), chỉ nhận khi các dòng cộng khớp bảng cân đối; {TOLD} kỳ mới nhất trong kho, "
                     "trang là trang của tệp nguon. Từ 2026 VNDirect không tách khoản này. Chỉ so đầu năm với cuối kỳ trong cùng một báo cáo: nhiều công ty nay tính cả lãi phải thu, nên không nối với số VNDirect "
                     "trước 2026. gach=true: công ty ghi “-”. thieu=true: không có số, không phải bằng 0. thay_ban_soat_xet=true: bản soát xét không đọc được nên lấy bản tự lập."}
