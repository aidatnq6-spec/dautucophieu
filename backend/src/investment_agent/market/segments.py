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
_UNIT = {"vnd", "dong", "trieu", "nghin", "ty", "usd"}
_ONE = re.compile(r"chi co (?:mot|1) bo phan|chi (?:hoat dong|kinh doanh) (?:trong|o) (?:mot|1) (?:linh vuc|bo phan|khu vuc)"
                  r"|(?:linh vuc|bo phan)(?: kinh doanh)? duy nhat|khong trinh bay (?:thong tin|bao cao) (?:theo )?bo phan")
_SENTENCE_END = re.compile(r"(?<=[.;])\s+")
_NOISE = re.compile(r"^\s*[^\W\d_]{1,2}\s+(?=\d)")  # an OCR'd margin mark before a heading: "l 38 THUYẾT MINH …"
_PERIOD_ONLY = re.compile(r"^(?:[a-z]{1,2}\s+)?(?:(?:so\s+)?(?:cuoi|dau)\s+(?:nam|ky)|nam\s*(?:nay|truoc)|ky\s*(?:nay|truoc)|20\d\d|\s)+$")
MIN_LETTERS = 3
_ASIDE = re.compile(r"loai tru|dieu chinh|khong phan bo")
_KEYS = (("doanh_thu", re.compile(r"^doanh thu(?!.*tai chinh)")), ("gia_von", re.compile(r"^gia von")),
         ("loi_nhuan_gop", re.compile(r"^loi nhuan gop")), ("lntt", re.compile(r"^(?:loi nhuan|lai) truoc thue")),
         ("loi_nhuan_bo_phan", re.compile(r"^(?:loi nhuan|ket qua(?: kinh doanh)?) (?:cua )?bo phan")),
         ("tai_san", re.compile(r"^(?:tai san bo phan|tong tai san)")), ("no_phai_tra", re.compile(r"^(?:no phai tra bo phan|tong no phai tra)")))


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
    if sum(c.isalpha() for c in label) < MIN_LETTERS or k == len(tokens):
        return None
    return label, [_value(t) for t in tokens[k:]]


def _key(label: str) -> str | None:
    folded = _fold(label).lstrip("-+ .0123456789")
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


def _pct(part: int, whole: int) -> float | None:
    return round(part / whole * 100, 1) if whole else None


def _tables(section: dict, nam: int | None) -> tuple[list[dict], list[dict]]:
    """Tables of a note: a header line ending in Tổng opens one; its rows are taken when they add up, listed as unread when not."""
    tables, unread = [], []
    table, back = None, []
    for page, line in section["lines"]:
        folded = _fold(line)
        row = _row(line)
        if row is None and _PERIOD_ONLY.fullmatch(folded):
            table = None  # a period line opens the next table (its header below) or one without a Tổng column
            back.append(line)
            continue
        if row is None and _header(line, folded):
            cols = _columns(line)
            table = {"trang": page, "ky": _period([line, *reversed(back[-3:])], nam), "tieu_de_cot": line.strip(), "n": None,
                     "cot": None, "don_vi": None, "dong": []}
            table["_cols"] = cols
            tables.append(table)
            back = []
            continue
        if row is None:
            words = folded.split()
            if table is not None and words and all(w in _UNIT for w in words) and table["n"] is None:
                n = sum(w in ("vnd", "dong", "usd") for w in words)
                if n:
                    table["n"] = n
                    per = len(words) // n
                    table["don_vi"] = " ".join(line.split()[:per]) if len(words) % n == 0 else None
            back.append(line)
            continue
        back = []
        if table is None:
            continue
        label, numbers = row
        n = table["n"] or (len(table["_cols"]) if len(table["_cols"]) >= 3 else None)
        if len(numbers) < 2:
            continue
        if n is None and len(numbers) < 3:
            continue
        if (n is not None and len(numbers) != n) or sum(numbers[:-1]) != numbers[-1]:
            unread.append({"nhan": label[:LABEL_CHARS], "trang": page, "ky": table["ky"]})
            continue
        total = numbers[-1]
        table["dong"].append({"nhan": label[:LABEL_CHARS], "khoa": _key(label), "so": numbers,
                              "ty_trong": [_pct(v, total) for v in numbers[:-1]]})
    out = []
    for t in tables:
        if not t["dong"]:
            continue
        width = len(t["dong"][0]["so"])
        cols = t.pop("_cols")
        t["cot"] = cols if len(cols) == width else None
        t.pop("n")
        rows = {d["khoa"]: d["so"] for d in t["dong"] if d["khoa"]}
        a, d = rows.get("tai_san"), rows.get("no_phai_tra")
        t["tai_san_thuan"] = [x - y for x, y in zip(a, d)] if a and d and len(a) == len(d) else None
        out.append(t)
    return out, unread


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
    muc, tables, unread = [], [], []
    for s in sections:
        text = "\n".join(line for _, line in s["lines"]).strip()
        pages = sorted({p for p, _ in s["lines"]}) or []
        muc.append({"loai": s["loai"], "tieu_de": s["tieu_de"], "trang": pages, "van_ban": text[:MAX_CHARS], "bi_cat": len(text) > MAX_CHARS})
        if s["loai"] == "thuyet_minh":
            found, missed = _tables(s, year)
            tables += found
            unread += missed
    one = []
    for m in muc:
        for sentence in _SENTENCE_END.split(" ".join(m["van_ban"].split())):
            if _ONE.search(_fold(sentence)) and sentence not in one:
                one.append(sentence)
    return {"ma": symbol, "thieu": False, "nam": nam, "tieu_de": record.get("tieu_de"), "nguon": record.get("nguon"),
            "lay_luc": record.get("lay_luc"), "so_trang": len(record.get("trang") or []), "muc": muc, "mot_bo_phan": one,
            "bang": tables, "khong_khop": unread, "ty_suat": _return(tables), "so_sanh": _compare(tables),
            "ghi_chu": None if muc else f"Không thấy mục Báo cáo bộ phận trong {record.get('tieu_de') or 'BCTC năm ' + str(nam)} (tìm theo tiêu đề mục)."}
