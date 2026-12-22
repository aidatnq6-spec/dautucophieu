"""Thuyết minh Báo cáo bộ phận (owner, 21/12/2026; docs/superpowers/specs/2026-12-21-bao-cao-bo-phan-design.md, bước 2).

Read at view time from Kho toàn văn BCTC (market/statement_text.py): the segment note of the latest annual statements kept, found by its
numbered heading ("26. BỘ PHẬN THEO LĨNH VỰC KINH DOANH", "37 BÁO CÁO BỘ PHẬN") and the policy paragraph ("3.24 Thông tin theo bộ phận"),
as read; the company's own sentences saying it has one segment; and table rows only when the segments (with eliminations) add up to the
Tổng column, so an OCR slip leaves the row out rather than a wrong figure in. Shares, net assets, pre-tax profit over net assets and the
change on the prior year are worked from rows taken that way. Nothing is inferred where the statements present no segments; the
"không phân bổ" lines are never spread.
"""

import re
from pathlib import Path

from .filings import plain
from .indirect_notes import _heading
from .statement_text import read_text

MAX_CHARS = 6000
LABEL_CHARS = 80
_POLICY = re.compile(r"^\s*\d{1,2}[.,]?\d{1,2}\s+(?:thong tin|bao cao)\s+(?:theo\s+)?bo phan")
_POLICY_END = re.compile(r"^\s*\d{1,2}[.,]?\d{1,2}\s+[a-z]")
_NUM = re.compile(r"\(?\d{1,3}(?:[.,]\d{3})*\)?|-")
_TOTAL = re.compile(r"(?:^|\s)(?:tong|tong cong|cong|hop nhat)\s*$")
_PERIOD_PREFIX = re.compile(r"^\s*(?:(?:so\s+)?(?:cuoi|dau)\s+(?:nam|ky)|nam\s*(?:nay|truoc)|ky\s*(?:nay|truoc)|nam\s+\d{4}|tai ngay[^A-Z]*?\d{4})\b\s*")
_NOW = re.compile(r"(?:so\s+)?cuoi\s+(?:nam|ky)|nam\s*nay|ky\s*nay")
_BEFORE = re.compile(r"(?:so\s+)?dau\s+(?:nam|ky)|nam\s*truoc|ky\s*truoc")
_YEAR = re.compile(r"\b(20\d\d)\b")
_ONE = re.compile(r"chi co (?:mot|1) bo phan|chi (?:hoat dong|kinh doanh) (?:trong|o) (?:mot|1) (?:linh vuc|bo phan|khu vuc)"
                  r"|(?:linh vuc|bo phan)(?: kinh doanh)? duy nhat|khong trinh bay (?:thong tin|bao cao) (?:theo )?bo phan")
_SENTENCE_END = re.compile(r"(?<=[.;])\s+")
_NOISE = re.compile(r"^\s*[^\W\d_]{1,2}\s+(?=\d)")  # an OCR'd margin mark before a heading: "l 38 THUYẾT MINH …"
_PERIOD_ONLY = re.compile(r"^(?:[a-z]{1,2}\s+)?(?:(?:so\s+)?(?:cuoi|dau)\s+(?:nam|ky)|nam\s*(?:nay|truoc)|ky\s*(?:nay|truoc)|(?:nam\s+)?20\d\d|\s)+$")
_UNIT_WORD = re.compile(r"^(?:trieu|nghin|ty)?(?:vnd|dong|usd)?$")
_UNIT_PHRASE = re.compile(r"(?:(?:trieu|nghin|ty)\s*)?(?:vnd|dong|usd)", re.I)
MIN_LETTERS = 3
_ASIDE = re.compile(r"loai tru|dieu chinh|khong phan bo")
_KEYS = (("doanh_thu", re.compile(r"^doanh thu(?!.*tai chinh)")), ("gia_von", re.compile(r"^gia von")),
         ("loi_nhuan_gop", re.compile(r"^loi nhuan gop")), ("lntt", re.compile(r"^(?:loi nhuan|lai) truoc thue")),
         ("loi_nhuan_bo_phan", re.compile(r"^(?:loi nhuan|ket qua(?: kinh doanh)?) (?:cua )?bo phan")),
         ("tai_san", re.compile(r"^(?:tong )?tai san(?: (?:cua )?bo phan)?(?: tai ngay.*)?$")),
         ("no_phai_tra", re.compile(r"^(?:tong )?no phai tra(?: (?:cua )?bo phan)?(?: tai ngay.*)?$")))
_ORDINAL = re.compile(r"^(?:[ivx]+|\d+|[a-z])\s*[.,)]\s*")


def _fold(text: str) -> str:
    return " ".join(plain(text).split())


def _sections(pages: list[str]) -> list[dict]:
    """The segment notes (numbered capital heading) and policy paragraphs, each with its pages (1-based) and lines as (page, line)."""
    out: list[dict] = []
    current: dict | None = None
    for number, page in enumerate(pages, 1):
        for line in page.splitlines():
            head = _heading(line) or _heading(_NOISE.sub("", line))
            folded = _fold(line)
            if head:
                words, continued = head
                segment = "bo phan" in _fold(words)
                if continued and current is not None and current["loai"] == "thuyet_minh" and segment:
                    continue
                current = {"loai": "thuyet_minh", "tieu_de": line.strip(), "lines": []} if segment else None
                if current:
                    out.append(current)
                continue
            if (current is None or current["loai"] == "chinh_sach") and _POLICY.match(folded):
                current = {"loai": "chinh_sach", "tieu_de": line.strip(), "lines": []}
                out.append(current)
                continue
            if current is not None and current["loai"] == "chinh_sach" and _POLICY_END.match(folded):
                current = None
                continue
            if current is not None:
                current["lines"].append((number, line))
    return out


def _value(token: str) -> int:
    if token == "-":
        return 0
    negative = token.startswith("(")
    n = int(re.sub(r"\D", "", token))
    return -n if negative else n


def _row(line: str) -> tuple[str, list[int]] | None:
    tokens = line.split()
    k = len(tokens)
    while k and _NUM.fullmatch(tokens[k - 1]):
        k -= 1
    label = " ".join(tokens[:k]).strip(" -+:")
    if sum(c.isalpha() for c in label) < MIN_LETTERS or not any(c.isdigit() for t in tokens[k:] for c in t):
        return None  # "- Đầu tư, giáo Loại trừ -": dashes alone are a header's, not a row of zeros
    return label, [_value(t) for t in tokens[k:]]


def _key(label: str) -> str | None:
    folded = _ORDINAL.sub("", _fold(label).lstrip("-+ "))
    return next((k for k, pattern in _KEYS if pattern.search(folded)), None)


def _columns(header: str) -> list[str]:
    folded = plain(header)
    m = _PERIOD_PREFIX.match(folded)
    rest = header[m.end():] if m else header
    names: list[list[str]] = []
    for word in rest.split():
        if word[0].isupper() or not names:
            names.append([word])
        else:
            names[-1].append(word)
    return [" ".join(n) for n in names]


def _header(line: str, folded: str) -> bool:
    """A column header: ends in Tổng (Cộng, Hợp nhất), no figure, not a capitals heading, two words or more before the total."""
    if not _TOTAL.search(folded) or _NUM.search(line.replace("-", "")):
        return False
    letters = [c for c in line if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) > 0.7 * len(letters):
        return False
    return len(_columns(line)) >= 2 and len(line.split()) >= 3


def _period(texts: list[str], nam: int | None) -> str | None:
    for text in texts:
        folded = _fold(text)
        if _NOW.search(folded):
            return "nay"
        if _BEFORE.search(folded):
            return "truoc"
        year = _YEAR.search(folded)
        if year and nam:
            return {nam: "nay", nam - 1: "truoc"}.get(int(year.group(1)))
    return None


def _row_period(labels: list[str], nam: int | None) -> str | None:
    """The period the asset and liability rows name themselves ("Tổng tài sản tại ngày cuối năm"), when they all name the same one."""
    found = {_period([label], nam) for label in labels}
    return found.pop() if len(found) == 1 else None


def _pct(part: int, whole: int) -> float | None:
    return round(part / whole * 100, 1) if whole else None


def _tables(section: dict, nam: int | None) -> tuple[list[dict], list[dict]]:
    """Tables of a note: a header line ending in Tổng opens one; its rows are taken when they add up, listed as unread when not."""
    tables, unread = [], []
    table, back, pending = None, [], None
    for page, line in section["lines"]:
        folded = _fold(line)
        row = _row(line)
        if row is None and _PERIOD_ONLY.fullmatch(folded):
            table = None  # a period line opens the next table (its header below) or one without a Tổng column
            back.append(line)
            continue
        if row is None and _header(line, folded):
            cols = _columns(line)
            table = {"trang": page, "ky": _period([line, *reversed(back[-3:])], nam), "tieu_de_cot": line.strip(), "n": None, "w": None,
                     "cot": None, "don_vi": None, "dong": []}
            table["_cols"] = cols
            tables.append(table)
            back = []
            continue
        if row is None:
            words = folded.split()
            if table is not None and words and all(w and _UNIT_WORD.match(w) for w in words):
                units = list(_UNIT_PHRASE.finditer(plain(line)))
                if units and table["n"] is None:
                    table["n"] = len(units)
                    table["don_vi"] = " ".join(line[units[0].start():units[0].end()].split())
            elif table is not None and sum(c.isalpha() for c in line) >= MIN_LETTERS:
                pending = line.strip()  # a label running onto the next line ("Kết quả kinh doanh trước chi phí")
            back.append(line)
            continue
        back = []
        carried, pending = pending, None
        if table is None:
            continue
        label, numbers = row
        if carried and label[:1].islower():
            label = f"{carried} {label}"
        n = table["n"] or table["w"]
        if len(numbers) < 2:
            continue
        if n is None and len(numbers) < 3:
            continue
        if (n is not None and len(numbers) != n) or sum(numbers[:-1]) != numbers[-1]:
            unread.append({"nhan": label[:LABEL_CHARS], "trang": page, "ky": table["ky"]})
            continue
        total = numbers[-1]
        table["w"] = len(numbers)
        table["dong"].append({"nhan": label[:LABEL_CHARS], "khoa": _key(label), "so": numbers,
                              "ty_trong": [_pct(v, total) for v in numbers[:-1]]})
    out = []
    for t in tables:
        if not t["dong"]:
            continue
        width = len(t["dong"][0]["so"])
        cols = t.pop("_cols")
        t["cot"] = cols if len(cols) == width else None
        t.pop("n"), t.pop("w")
        if t["ky"] is None:  # no period line above the header: the one the balance rows name (owner, 22/12/2026)
            t["ky"] = _row_period([d["nhan"] for d in t["dong"] if d["khoa"] in ("tai_san", "no_phai_tra")], nam)
        rows = {d["khoa"]: d["so"] for d in t["dong"] if d["khoa"]}
        a, d = rows.get("tai_san"), rows.get("no_phai_tra")
        t["tai_san_thuan"] = [x - y for x, y in zip(a, d)] if a and d and len(a) == len(d) else None
        out.append(t)
    return out, unread


def _cells(line: str) -> tuple[str, list[int | None]] | None:
    """(label, [this year, prior year]) of a two-column line; a misread cell (a token with digits that is no figure, "S.124.8901.371")
    before a single figure makes this year's cell None. None when the line has no figure."""
    tokens = line.split()
    k = len(tokens)
    while k and _NUM.fullmatch(tokens[k - 1]):
        k -= 1
    numbers = [_value(t) for t in tokens[k:]]
    if not any(c.isdigit() for t in tokens[k:] for c in t) or len(numbers) > 2:
        return None
    garbled = k and any(c.isdigit() for c in tokens[k - 1])
    label = " ".join(tokens[:k - 1] if garbled else tokens[:k]).strip(" -+:\\,.¿")
    if len(numbers) == 1:
        if not garbled:
            return None
        numbers = [None, numbers[0]]
    return label, numbers


def _two_period_tables(section: dict) -> tuple[list[dict], list[dict]]:
    """Tables by region without a Tổng column (owner, 21/12/2026): a "Năm nay Năm trước" line, then blocks of a title, lines of two
    figures and a total line without a label (or "Tổng …"). Each year is taken when its lines add up to its total; else it is unread."""
    blocks, unread = [], []
    context, block = None, None

    def close():
        nonlocal block
        if block and block["tong"] is not None and block["dong"]:
            out = {"trang": block["trang"], "tieu_de": block["tieu_de"], "khoa": _key(block["tieu_de"] or ""), "don_vi": context["don_vi"]}
            for i, ky in enumerate(("nay", "truoc")):
                values = [r[1][i] for r in block["dong"]]
                total = block["tong"][i]
                if total is not None and None not in values and sum(values) == total:
                    out[ky] = {"dong": [{"nhan": r[0][:LABEL_CHARS], "so": v, "ty_trong": _pct(v, total)} for r, v in zip(block["dong"], values)],
                               "tong": total}
                else:
                    out[ky] = None
                    unread.append({"nhan": (block["tieu_de"] or block["dong"][0][0])[:LABEL_CHARS], "trang": block["trang"], "ky": ky})
            if out["nay"] or out["truoc"]:
                now, before = out["nay"], out["truoc"]
                out["thay_doi"] = ([None if not b["so"] else round((a["so"] - b["so"]) / abs(b["so"]) * 100, 1) for a, b in zip(now["dong"], before["dong"])]
                                   + [round((now["tong"] - before["tong"]) / abs(before["tong"]) * 100, 1) if before["tong"] else None]
                                   if now and before else None)
                blocks.append(out)
        block = None

    for page, line in section["lines"]:
        folded = _fold(line)
        if _PERIOD_ONLY.fullmatch(folded) or _header(line, folded):
            close()
            context = {"don_vi": None} if _NOW.search(folded) and _BEFORE.search(folded) else None
            continue
        if context is None:
            continue
        words = folded.split()
        if words and all(w and _UNIT_WORD.match(w) for w in words):
            units = list(_UNIT_PHRASE.finditer(plain(line)))
            if units and context["don_vi"] is None:
                context["don_vi"] = " ".join(line[units[0].start():units[0].end()].split())
            continue
        cells = _cells(line)
        if cells is None:
            if sum(c.isalpha() for c in line) >= MIN_LETTERS:
                close()
                if len(line) <= LABEL_CHARS and not line.rstrip().endswith((".", ":")):
                    block = {"trang": page, "tieu_de": line.strip(" -+:\\,.¿\t"), "dong": [], "tong": None}
            continue
        label, numbers = cells
        letters = sum(c.isalpha() for c in label)
        if block is None:
            block = {"trang": page, "tieu_de": None, "dong": [], "tong": None}
        if letters < MIN_LETTERS or _fold(label).startswith(("tong", "cong")):
            block["tong"] = numbers
            close()
        else:
            block["dong"].append((label, numbers))
    close()
    return blocks, unread


def _aside(name: str | None) -> bool:
    return bool(name and _ASIDE.search(_fold(name)))


def _segment_positions(table: dict) -> list[int]:
    width = len(table["dong"][0]["so"])
    cols = table["cot"]
    return [i for i in range(width - 1) if not (cols and _aside(cols[i]))]


def _return(tables: list[dict]) -> dict | None:
    """Pre-tax profit (or the segment result) of the year over the year-end net assets, segment by segment, the columns matched by name."""
    assets = next((t for t in tables if t["ky"] == "nay" and t["tai_san_thuan"]), None)
    profit = None
    for key in ("lntt", "loi_nhuan_bo_phan"):
        profit = next(((t, d) for t in tables if t["ky"] == "nay" for d in t["dong"] if d["khoa"] == key), None)
        if profit:
            break
    if not assets or not profit:
        return None
    pt, row = profit
    pairs = []
    if assets["cot"] and pt["cot"]:
        for i in _segment_positions(assets):
            name = assets["cot"][i]
            if name in pt["cot"][:-1]:
                pairs.append((name, i, pt["cot"].index(name)))
    elif len(assets["dong"][0]["so"]) == len(row["so"]):
        pairs = [(None, i, i) for i in _segment_positions(assets)]
    if not pairs:
        return None
    net = [assets["tai_san_thuan"][i] for _, i, _ in pairs]
    pbt = [row["so"][j] for _, _, j in pairs]
    return {"cot": [n for n, _, _ in pairs] if pairs[0][0] is not None else None, "lntt": pbt, "tai_san_thuan": net,
            "phan_tram": [round(p / v * 100, 1) if v > 0 else None for p, v in zip(pbt, net)], "trang": [pt["trang"], assets["trang"]]}


def _same_columns(a: dict, b: dict) -> bool:
    return len(a["dong"][0]["so"]) == len(b["dong"][0]["so"]) and a["cot"] == b["cot"]


def _compare(tables: list[dict]) -> list[dict]:
    out = []
    for now in (t for t in tables if t["ky"] == "nay"):
        for row in (d for d in now["dong"] if d["khoa"]):
            prior = next((d for t in tables if t["ky"] == "truoc" and _same_columns(now, t) for d in t["dong"] if d["khoa"] == row["khoa"]), None)
            if prior is None:
                continue
            cols = now["cot"]
            change = [None if (cols and _aside(cols[i])) or not p else round((v - p) / abs(p) * 100, 1)
                      for i, (v, p) in enumerate(zip(row["so"], prior["so"]))]
            out.append({"khoa": row["khoa"], "nhan": row["nhan"], "cot": cols, "nay": row["so"], "truoc": prior["so"], "thay_doi": change})
    return out


def segment_view(data_dir: Path, ma: str) -> dict:
    """The segment note of the ticker's latest annual statements kept whole, or thieu with the reason."""
    symbol = (ma or "").strip().upper()
    record = read_text(data_dir, symbol)
    if not record:
        return {"ma": symbol, "thieu": True,
                "ly_do": f"Chưa đọc trọn BCTC năm của {symbol}: kho toàn văn đọc dần cuối lượt 08:30, tối đa 30 phút một ngày."}
    nam = record.get("nam")
    year = int(nam) if str(nam).isdigit() else None
    sections = _sections(record.get("trang") or [])
    muc, tables, unread, two = [], [], [], []
    for s in sections:
        text = "\n".join(line for _, line in s["lines"]).strip()
        pages = sorted({p for p, _ in s["lines"]}) or []
        muc.append({"loai": s["loai"], "tieu_de": s["tieu_de"], "trang": pages, "van_ban": text[:MAX_CHARS], "bi_cat": len(text) > MAX_CHARS})
        if s["loai"] == "thuyet_minh":
            found, missed = _tables(s, year)
            tables += found
            unread += missed
            pairs, missed = _two_period_tables(s)
            two += pairs
            unread += missed
    one = []
    for m in muc:
        for sentence in _SENTENCE_END.split(" ".join(m["van_ban"].split())):
            if _ONE.search(_fold(sentence)) and sentence not in one:
                one.append(sentence)
    return {"ma": symbol, "thieu": False, "nam": nam, "tieu_de": record.get("tieu_de"), "nguon": record.get("nguon"),
            "lay_luc": record.get("lay_luc"), "so_trang": len(record.get("trang") or []), "muc": muc, "mot_bo_phan": one,
            "bang": tables, "bang_hai_ky": two, "khong_khop": unread, "ty_suat": _return(tables), "so_sanh": _compare(tables),
            "ghi_chu": None if muc else f"Không thấy mục Báo cáo bộ phận trong {record.get('tieu_de') or 'BCTC năm ' + str(nam)} (tìm theo tiêu đề mục)."}


SERIES_CHARS, MAX_SERIES, MAX_SUGGESTIONS = 40, 12, 2  # the limits of a Số liệu vận hành group


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", plain(name)).strip("-")[:40]


GROUPS = {"doanh_thu": "Doanh thu theo mảng", "lntt": "LNTT theo mảng", "loi_nhuan_bo_phan": "Lợi nhuận bộ phận theo mảng",
          "loi_nhuan_gop": "Lợi nhuận gộp theo mảng"}
KINDS = (("doanh_thu",), ("lntt", "loi_nhuan_bo_phan", "loi_nhuan_gop"))  # Lợi nhuận theo mảng (owner, 21/12/2026): the first kind a table has


def _header_words(table: dict) -> str:
    """The column header without its period words ("Năm nay", "Số đầu năm"), to match an unnamed table across years."""
    folded = _fold(table["tieu_de_cot"])
    m = _PERIOD_PREFIX.match(folded)
    return folded[m.end():] if m else folded


def _same_table(now: dict, before: dict) -> bool:
    if len(now["dong"][0]["so"]) != len(before["dong"][0]["so"]):
        return False
    return now["cot"] == before["cot"] if now["cot"] or before["cot"] else _header_words(now) == _header_words(before)


def operating_suggestions(view: dict) -> list[dict]:
    """Gợi ý nhập Số liệu vận hành (owner, 21/12/2026, bước 4): each year-end table's revenue row, and its profit row (LNTT, else the
    segment result, else gross profit), that add up, as yearly stacked groups named by the row's kind ("Doanh thu theo mảng", "LNTT theo
    mảng"…; the eliminations a line of their own, so the group's total is the Tổng column), with the prior year from the table of the
    same columns and the same kind of row. Columns whose names were not read come numbered ("Cột 1"), with the header as read, for the
    owner to name before the group is made (can_dat_ten); nothing is saved here."""
    if view.get("thieu"):
        return []
    nam = str(view.get("nam") or "")
    tables = view.get("bang") or []
    link = f": {view['nguon']}" if view.get("nguon") else ""
    out: list[dict] = []
    for kinds in KINDS:
        made = 0
        for now in (t for t in tables if t["ky"] == "nay"):
            width = len(now["dong"][0]["so"])
            series = now["cot"][:-1] if now["cot"] else [f"Cột {i}" for i in range(1, width)]  # the owner names them (21/12/2026)
            if (not nam.isdigit() or len(series) > MAX_SERIES or len(set(series)) != len(series)
                    or any(len(s) > SERIES_CHARS for s in series)):
                continue
            row = next((d for key in kinds for d in now["dong"] if d["khoa"] == key), None)
            if row is None:
                continue
            key = row["khoa"]
            periods = [{"ky": nam, "values": {s: str(v) for s, v in zip(series, row["so"])}, "tong": str(row["so"][-1]),
                        "nguon": f"BCTC năm {nam}, thuyết minh Báo cáo bộ phận, trang {now['trang']}{link}"}]
            prior = next(((t, d) for t in tables if t["ky"] == "truoc" and _same_table(now, t) for d in t["dong"] if d["khoa"] == key), None)
            if prior:
                table, before = prior
                periods.append({"ky": str(int(nam) - 1), "values": {s: str(v) for s, v in zip(series, before["so"])}, "tong": str(before["so"][-1]),
                                "nguon": f"BCTC năm {nam}, thuyết minh Báo cáo bộ phận, trang {table['trang']} (năm trước){link}"})
            name = GROUPS[key]
            if any(o["ten"] == name for o in out):
                name = f"{name}, trang {now['trang']}"
            out.append({"nhom_id": _slug(name), "ten": name, "don_vi": now["don_vi"] or "VND", "series": series, "ky": periods,
                        "can_dat_ten": not now["cot"], "tieu_de_cot": now["tieu_de_cot"]})
            made += 1
            if made == MAX_SUGGESTIONS:
                break
    if nam.isdigit():
        out += _two_period_suggestions(view.get("bang_hai_ky") or [], nam, link, {o["ten"] for o in out})
    return out


def _two_period_suggestions(blocks: list[dict], nam: str, link: str, taken: set[str]) -> list[dict]:
    """Gợi ý Số liệu vận hành từ bảng khu vực (owner, 21/12/2026): a revenue or profit block of a two-column table, its lines (named as
    read) the group's lines and its title as read the group's name (else the kind's name); each year whose lines add up to its total."""
    out: list[dict] = []
    for kinds in KINDS:
        made = 0
        for b in (b for b in blocks if b.get("khoa") in kinds):
            years = [(ky, b[k]) for ky, k in ((nam, "nay"), (str(int(nam) - 1), "truoc")) if b.get(k)]
            series = [d["nhan"] for d in years[0][1]["dong"]] if years else []
            if (not series or len(series) > MAX_SERIES or len(set(series)) != len(series) or any(len(s) > SERIES_CHARS for s in series)
                    or any([d["nhan"] for d in y["dong"]] != series for _, y in years)):
                continue
            periods = [{"ky": ky, "values": {d["nhan"]: str(d["so"]) for d in y["dong"]}, "tong": str(y["tong"]),
                        "nguon": f"BCTC năm {nam}, thuyết minh Báo cáo bộ phận, trang {b['trang']}{'' if ky == nam else ' (năm trước)'}{link}"}
                       for ky, y in years]
            name = b.get("tieu_de") or GROUPS[b["khoa"]]
            if name in taken:
                name = f"{name}, trang {b['trang']}"
            taken.add(name)
            out.append({"nhom_id": _slug(name), "ten": name[:80], "don_vi": b.get("don_vi") or "VND", "series": series, "ky": periods,
                        "can_dat_ten": False, "tieu_de_cot": None})
            made += 1
            if made == MAX_SUGGESTIONS:
                break
    return out
