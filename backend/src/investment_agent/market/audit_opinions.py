"""Ý kiến kiểm toán (owner, 13/12/2026; docs/superpowers/specs/2026-12-13-y-kien-kiem-toan-design.md).

The 20:00 run reads the first pages of each watched ticker's audited annual statements of the three latest years from CafeF (consolidated
first, the parent's own when a year has no consolidated one), finds the independent auditor's report by the auditor's responsibilities
paragraph (a table of contents never has it) and keeps those pages as read in data/audit-opinions/<MÃ>.json. The kind of opinion is worked
out when it is shown, so a better rule needs no download: disclaimer, adverse, qualified or unmodified, an emphasis of matter, a doubt on
going concern, and the opinion paragraph quoted. A company's letter bound before the statements ("so that the 2020 statements are no
longer qualified") and denials ("although we do not qualify our conclusion") are not opinions. Public filings; no AI, nothing summarised.
"""

import json
import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from .filings import MAX_BYTES, ROBOTS_NO, _folded_with_map, _robots, is_parent_only, plain

CAFEF_URL = "https://cafef.vn/du-lieu/Ajax/PageNew/FileBCTC.ashx?Symbol={ma}&Type=1&Year=0"
DIR = "audit-opinions"
YEARS, PAGES, AFTER, QUOTE = 3, 20, 3, 400
STAMP_CHARS = 400  # a page with less text is read by OCR
MAX_ATTEMPTS = 3
_SYMBOL = re.compile(r"^[A-Z0-9]{3,10}$")
_ANCHOR = re.compile(r"trach nhiem cua kiem toan vien")
# the opinion heading with OCR slips ("Ý hiển của Kiểm toán viên", "y kin cua kim toan vien"; live run 13/12/2026)
_FALLBACK = re.compile(r"\by \w{1,6} c\w{1,2}a ki\w{0,2}m to\w{1,2}n vien")
# a review report's opening sentence and its conclusion heading, with the OCR slips of real reports (13/12/2026: "Kiểm tuan viên",
# "Kết luận cun Kiểm toán viên"); a file read before these were looked for, without a report found, is read again once (DETECT_VERSION)
_OPENING = re.compile(r"chung t\w{1,2}i da (?:thuc hien )?so\w{1,2}t xet")
_REVIEW_HEAD = re.compile(r"ket lu\w{1,2}n c\w{1,2} ki\w{0,2}m t\w{1,2}n vien")
DETECT_VERSION = 2
_TITLE, TITLE_CHARS = re.compile(r"bao cao kiem toan doc lap"), 1000  # the report's own page is long, a contents page short
_DENIED = re.compile(r"khong (?:\w+ ){0,3}(?:y kien|ket luan)(?: kiem toan| soat xet)? (?:ngoai tru|trai nguoc)")
_KINDS = (("tu_choi", re.compile(r"tu choi (?:dua ra|cho) y kien|chung toi khong (?:the )?dua ra y kien")),
          ("trai_nguoc", re.compile(r"y kien (?:kiem toan )?trai nguoc")),
          ("ngoai_tru", re.compile(r"y kien (?:kiem toan )?ngoai tru|theo y kien cua chung toi,? ngoai tru")))
_CLEAN = (re.compile(r"y kien cua kiem toan vien"), _FALLBACK, re.compile(r"theo y kien cua chung toi"))
_BASIS = re.compile(r"co so cua (?:viec )?$")
_LEADS = re.compile(r"^\W*(?:theo|th\w{0,2} \S* ?kien|chung toi khong)")
_EMPHASIS = re.compile(r"nhan manh")
_GOING = re.compile(r"nghi ngo dang ke ve kha nang hoat dong lien tuc|khong chac chan trong yeu lien quan den (?:kha nang )?hoat dong lien tuc")
KINDS = {"chap_nhan": "chấp nhận toàn phần", "ngoai_tru": "ngoại trừ", "trai_nguoc": "trái ngược", "tu_choi": "từ chối đưa ra ý kiến"}
# Kết luận soát xét bán niên (owner, 13/12/2026): a review report says "kết luận", and always "we do not express an audit opinion", which is
# not a disclaimer; real reports read 13/12/2026 (clean, qualified, disclaimer of conclusion, emphasis on going concern)
REVIEW_YEARS, REVIEW_MONTH = 2, 8  # the half-year review is due 45 days after 30 June: looked for from August
_REVIEW_KINDS = (("tu_choi", re.compile(r"tu choi (?:dua ra|cho) ket luan|chung toi khong (?:the )?dua ra ket luan")),
                 ("trai_nguoc", re.compile(r"ket luan (?:soat xet )?trai nguoc")),
                 ("ngoai_tru", re.compile(r"ket luan (?:soat xet )?ngoai tru")))
_REVIEW_CLEAN = (re.compile(r"ket lu\w{1,2}n c\w{1,2} ki\w{0,2}m t\w{1,2}n vien"), re.compile(r"khong th\w{0,2}y co v\w{1,2}n d\w{1,2} gi khien"))
_REVIEW_LEADS = re.compile(r"^\W*(?:can cu|chung toi khong|do tam quan trong)")
_REVIEW_BASIS = re.compile(r"co so (?:cua |dua ra )?(?:viec )?$")
REVIEW_KINDS = {"chap_nhan": "chấp nhận toàn phần", "ngoai_tru": "ngoại trừ", "trai_nguoc": "trái ngược", "tu_choi": "từ chối đưa ra kết luận"}
# Lợi nhuận đối chiếu BCTC đã kiểm toán (owner, 13/12/2026): the income statement pages of the audited annual statements, kept verbatim
# ("kqkd"), and their profit after tax line (code 60; a bank's has no code), with the shapes of real statements read 13/12/2026
INCOME_PAGES = 3
_INCOME_TITLE = re.compile(r"bao cao ket qua (?:hoat dong)?")
_PROFIT = re.compile(r"loi nhuan(?:/\(lo\))? (?:ke toan |thuan )?sau thue")
_NOT_PROFIT = re.compile(r"chua phan phoi|cong ty me|co dong|ngan hang me|khong kiem soat|hoan lai")
_NUMBER = re.compile(r"\(?-?\d{1,4}(?:[.,]\d{3})+\)?")
_UNIT = re.compile(r"don vi(?: tinh)?\s*:?\s*(trieu|nghin|ngan|dong|vnd)")
UNITS = {"trieu": 1_000_000, "nghin": 1000, "ngan": 1000, "dong": 1, "vnd": 1}
# Số liệu so sánh được trình bày lại (owner, 21/12/2026; Đọc BCTC IV.1): a column titled "(trình bày lại)" or the words điều chỉnh hồi tố,
# on the kept pages; 12 of 60 watched tickers' latest annual statements had the column on 21/12/2026, none said hồi tố in the first 20 pages
_RESTATED = re.compile(r"\(\s*trinh bay lai|trinh bay lai\s*[)\]]|dieu chinh hoi to")
LINE_CHARS = 200
# Thuyết minh Số liệu so sánh (owner, 21/12/2026): the whole latest annual file of a ticker whose comparative column says "(trình bày lại)",
# OCR'd at 20:00, four files a night; five whole files read 21/12/2026: two restated their figures (one with a "Số liệu so sánh" note
# tabling what was shown, the adjustment and what is shown now), three only the earnings per share (VAS 30). A table header "Số trình bày
# lại", "đã được trình bày lại theo…" count; "trình bày tại thuyết minh" read as "lại" by OCR, a policy's "điều chỉnh hồi tố những giá trị
# tạm thời" and "phi hồi tố" do not
_FULL = re.compile(r"\(\s*trinh bay lai|trinh bay lai\s*[)\]]|so trinh bay lai|duoc trinh bay lai (?!thuyet minh|o muc|tai)"
                   r"|(?<!phi )dieu chinh hoi to (?=.{0,60}(?:so lieu|du lieu|so du))")
_EPS = re.compile(r"lai (?:co ban |suy giam )?(?:tren|tren moi) co phieu|\beps\b")
_NOTE = re.compile(r"(?<!\S)(\d{1,2}\s*[.)]?\s*so lieu so sanh)(?!.{0,20}(?:cua bao cao|la so lieu tren))")
FULL_FILES, FULL_SECONDS, FULL_FILE_SECONDS = 4, 900, 300  # owner, 21/12/2026: four files, at most 15 minutes a night
KEEP_PAGES, LINES_SHOWN, NOTE_CHARS = 16, 2, 1500
# Bảng điều chỉnh (owner, 21/12/2026): a note tabling what was shown, the adjustment and what is shown now, its header glued or misread
# by OCR ("Sốđãtrìnhbảy Điềuchinh", "Sốdđãtrìnhbảy Đểềuchinh"); a row is taken only when it adds up, as OCR slips digits
_TABLE_OLD = re.compile(r"so\s?d{1,2}a\s?trinh\s?b\w{1,2}y|so (?:lieu )?da bao cao")
_TABLE_ADJ = re.compile(r"d\w{1,3}u\s?ch\w{1,3}nh")
_FIGURE = re.compile(r"(?<![\d.,])\(?-?\d{1,3}(?:[.,]\d{3})*\)?(?![\d.,])|(?<!\S)-(?!\S)")
_LABEL_JUNK = re.compile(r"^(?:\W+|[a-zñìïĩ]{1,2}\s+|\d{1,3}\s+)*")
ADJUSTED = (("retained", re.compile(r"chua phan phoi")), ("npat_parent", re.compile(r"loi nhuan.*(?:ngan hang me|cong ty me)")),
            ("pbt", re.compile(r"loi nhuan (?:ke toan )?truoc thue")),
            ("npat", re.compile(r"loi nhuan (?:ke toan )?sau thue(?!.*(?:thieu so|khong kiem soat))")),
            ("equity", re.compile(r"von chu so huu|von va cac quy")))


def _page_words(text: str) -> str:
    return " ".join(plain(text).split())


def audit_section(pages: list[str]) -> dict | None:
    """The auditor's report: from the page with the auditor's responsibilities (failing that, the auditor's opinion heading, then a
    long page titled as the independent auditor's report) to AFTER pages after it, 1-based; None when none is there."""
    words = [_page_words(p) for p in pages]
    for found in (lambda w: _ANCHOR.search(w), lambda w: _FALLBACK.search(w), lambda w: _OPENING.search(w), lambda w: _REVIEW_HEAD.search(w),
                  lambda w: len(w) >= TITLE_CHARS and _TITLE.search(w)):
        at = next((i for i, w in enumerate(words) if found(w)), None)
        if at is not None:
            end = min(len(pages), at + AFTER + 1)
            return {"pages": list(range(at + 1, end + 1)), "text": pages[at:end]}
    return None


def income_pages(pages: list[str]) -> dict:
    """The income statement pages (titled, with a profit after tax line), 1-based, at most INCOME_PAGES."""
    hits = [i for i, p in enumerate(pages) if _INCOME_TITLE.search(w := _page_words(p)) and _PROFIT.search(w)][:INCOME_PAGES]
    return {"pages": [i + 1 for i in hits], "text": [pages[i] for i in hits]}


def _amount(token: str) -> Decimal:
    negative = token.startswith("(") or token.startswith("-")
    value = Decimal(re.sub(r"[^0-9]", "", token))
    return -value if negative else value


def audited_profit(texts: list[str]) -> dict:
    """The profit after tax of the year on the first of the pages that shows it (the first figure after the label, on its line or the
    next; in brackets a loss), the unit the page states (None when it states none) and the line read; nothing guessed."""
    for k, text in enumerate(texts):
        lines = text.splitlines()
        for i, line in enumerate(lines):
            folded = plain(line)
            label = _PROFIT.search(folded)
            if not label or _NOT_PROFIT.search(folded[label.end():]):
                continue
            number = _NUMBER.search(line, label.end())
            shown = line.strip()
            if number is None and i + 1 < len(lines) and not _PROFIT.search(plain(lines[i + 1])):
                number, shown = _NUMBER.search(lines[i + 1]), f"{line.strip()} {lines[i + 1].strip()}"
            if number is None:
                continue
            unit = _UNIT.search(plain(text))
            return {"value": _amount(number[0]), "unit": UNITS[unit[1]] if unit else None, "line": shown, "page": k}
    return {"value": None, "unit": None, "line": None, "page": None}


def _quote(text: str, where: list[int], pos: int) -> str:
    piece = " ".join(text[where[pos]:].split())
    return piece[:QUOTE] + ("…" if len(piece) > QUOTE else "")


def _heading(folded: str, pattern: re.Pattern, leads: re.Pattern = _LEADS, basis: re.Pattern = _BASIS) -> int | None:
    """The opinion heading: the first match followed by its paragraph ("Theo ý kiến …", "Chúng tôi …"), else the first that is not
    the basis paragraph's title ("Cơ sở của ý kiến …") or a mention before it, else the first match."""
    found = [m for m in pattern.finditer(folded)]
    if not found:
        return None
    titled = [m.start() for m in found if not basis.search(folded[max(0, m.start() - 20):m.start()])]
    led = [p for p, m in zip([m.start() for m in found], found) if leads.search(folded[m.end():m.end() + 40])]
    return (led or titled or [found[0].start()])[0]


def classify(texts: list[str], *, review: bool = False) -> dict:
    """The kind of opinion in the auditor's report pages (review: the conclusion of a half-year review report), whether it has an
    emphasis of matter or a doubt on going concern, and the opinion paragraph as read (QUOTE characters)."""
    kinds, clean = (_REVIEW_KINDS, _REVIEW_CLEAN) if review else (_KINDS, _CLEAN)
    leads, basis = (_REVIEW_LEADS, _REVIEW_BASIS) if review else (_LEADS, _BASIS)
    text = " ".join(unicodedata.normalize("NFC", t) for t in texts)
    folded, where = _folded_with_map(text)
    folded = _DENIED.sub(lambda m: " " * len(m.group()), folded)
    kind, at = None, None
    for name, pattern in kinds:
        at = _heading(folded, pattern, leads, basis)
        if at is not None:
            kind = name
            break
    if kind is None:
        for pattern in clean:
            at = _heading(folded, pattern, leads, basis)
            if at is not None:
                kind = "chap_nhan"
                break
    return {"kind": kind, "emphasis": bool(_EMPHASIS.search(folded)), "going_concern": bool(_GOING.search(folded)),
            "quote": _quote(text, where, at) if at is not None else None}


def classify_review(texts: list[str]) -> dict:
    return classify(texts, review=True)


def _pick(rows: list[dict], time: str, mark: str, keep: int) -> list[dict]:
    by_year: dict[str, list[dict]] = {}
    for row in rows:
        m = re.fullmatch(time, str(row.get("Time") or "").strip())
        link, name = str(row.get("Link") or "").split("?")[0], str(row.get("Name") or "").strip()
        if not m or not link.lower().endswith(".pdf") or mark not in plain(name):
            continue
        by_year.setdefault(m[1], []).append({"nam": m[1], "url": link, "nhan": name})
    return [sorted(by_year[y], key=lambda r: is_parent_only(r["nhan"]))[0] for y in sorted(by_year, reverse=True)[:keep]]


def review_reports(rows: list[dict]) -> list[dict]:
    """CafeF's reviewed half-year statements ("Q2/<year>", "đã soát xét") of the REVIEW_YEARS latest years, one a year: consolidated first."""
    return _pick(rows, r"Q2/(\d{4})", "soat xet", REVIEW_YEARS)


def annual_reports(rows: list[dict]) -> list[dict]:
    """CafeF's audited annual statements ("CN/<year>") of the YEARS latest years, one a year: consolidated first."""
    return _pick(rows, r"CN/(\d{4})", "kiem toan", YEARS)


class AuditStore:
    def __init__(self, root: Path):
        self.root = Path(root)

    def _path(self, ma: str) -> Path:
        if not _SYMBOL.fullmatch(ma or ""):
            raise ValueError("invalid symbol")
        return self.root / f"{ma}.json"

    def read(self, ma: str) -> dict | None:
        try:
            path = self._path(ma)
        except ValueError:
            return None
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def _write(self, path: Path, data: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    def save(self, ma: str, record: dict) -> None:
        self._write(self._path(ma), record)

    def state(self) -> dict:
        path = self.root / "_state.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}

    def save_state(self, state: dict) -> None:
        self._write(self.root / "_state.json", state)


def _retry(y: dict, annual: bool = False) -> bool:
    """A file read in full (PAGES pages) without its report found, before the review anchors: read again once; an annual file read
    before its income statement pages were kept (no "kqkd"): read again once too."""
    return ((annual and "kqkd" not in y)
            or (not y.get("van_ban") and (y.get("so_trang_doc") or 0) >= PAGES and (y.get("doc_lai") or 0) < DETECT_VERSION))


def _due(record: dict | None, now) -> bool:
    """Whether to list the ticker's statements tonight: fewer than YEARS years kept or last year's report not read yet; fewer than
    REVIEW_YEARS half-years kept or the latest one out (this year's from August) not read yet."""
    years, halves = (record or {}).get("years") or {}, (record or {}).get("ban_nien") or {}
    half = now.year if now.month >= REVIEW_MONTH else now.year - 1
    return (len(years) < YEARS or max(years) < str(now.year - 1) or len(halves) < REVIEW_YEARS or max(halves) < str(half)
            or any(_retry(y, True) for y in years.values()) or any(_retry(y) for y in halves.values()))


def sync_audit_opinions(data_dir: Path, symbols: list[str], *, get_text, get_bytes, read_pdf, now, clock=None, sleep=None,
                        max_files: int = 30, budget_seconds: float = 1200, file_seconds: float = 90) -> dict:
    """Read up to max_files audited annual statements not read yet, the latest year of every ticker first, within the time budget;
    read_pdf(bytes) -> the texts of the first PAGES pages. A year read is kept even without an auditor's report found (said when shown);
    a file failing is tried again on three nights, a file over 30 MB never."""
    import time

    from investment_agent.insights.whole_file import StillReading, why
    clock, sleep = clock or time.monotonic, sleep or time.sleep
    start = clock()
    store = AuditStore(Path(data_dir) / DIR)
    state, robots, todo, errors, skipped, reading = store.state(), {}, [], {}, {}, {}
    for ma in symbols:
        if not _SYMBOL.fullmatch(ma or "") or not _due(store.read(ma), now):
            continue
        url = CAFEF_URL.format(ma=ma)
        if not _robots(url, get_text, robots):
            skipped[f"{ma} cafef"] = ROBOTS_NO
            continue
        try:
            rows = json.loads(get_text(url)).get("Data") or []
        except Exception as exc:  # noqa: BLE001 - one ticker's list failing never stops the others
            errors[f"{ma} cafef"] = f"error:{type(exc).__name__}"
            continue
        finally:
            sleep(1)
        record = store.read(ma) or {}
        for part, reports, tag in (("years", annual_reports(rows), ""), ("ban_nien", review_reports(rows), "6T")):
            kept = record.get(part) or {}
            for r in reports:
                key = f"{ma}/{tag}{r['nam']}"
                seen = state.get(key) or {}
                if (r["nam"] in kept and not _retry(kept[r["nam"]], part == "years")) or seen.get("skipped") or seen.get("attempts", 0) >= MAX_ATTEMPTS:
                    continue
                if not _robots(r["url"], get_text, robots):
                    skipped[f"{ma} {tag}{r['nam']}"] = ROBOTS_NO
                    continue
                todo.append({**r, "ma": ma, "trang_nguon": url, "part": part, "tag": tag})
    todo.sort(key=lambda r: r["nam"], reverse=True)
    read, tried = 0, 0
    for r in todo:
        if tried >= max_files or budget_seconds - (clock() - start) < file_seconds:
            break
        tried += 1
        key, label = f"{r['ma']}/{r['tag']}{r['nam']}", f"{r['ma']} {r['tag']}{r['nam']}"
        entry = state.setdefault(key, {"nguon": r["url"]})
        entry["attempts"] = entry.get("attempts", 0) + 1
        store.save_state(state)
        try:
            data = get_bytes(r["url"])
            if len(data) > MAX_BYTES:
                entry["skipped"] = skipped[label] = "tệp quá 30 MB"
                store.save_state(state)
                continue
            pages = [unicodedata.normalize("NFC", p) for p in read_pdf(data)][:PAGES]
        except StillReading as exc:  # goes on the next night, uses up no try
            entry["attempts"] -= 1
            store.save_state(state)
            reading[label] = str(exc)
            continue
        except Exception as exc:  # noqa: BLE001 - one file failing never stops the others
            errors[label] = why(exc)
            continue
        section = audit_section(pages) or {"pages": [], "text": []}
        record = store.read(r["ma"]) or {"ma": r["ma"], "years": {}}
        record.setdefault(r["part"], {})[r["nam"]] = {"tieu_de": r["nhan"], "nguon": r["url"], "trang_nguon": r["trang_nguon"], "lay_luc": now.isoformat(),
                                     "so_trang_doc": len(pages), "trang": section["pages"], "van_ban": section["text"],
                                                  "doc_lai": DETECT_VERSION}
        if r["part"] == "years":
            income = income_pages(pages)
            record[r["part"]][r["nam"]]["kqkd"] = {"trang": income["pages"], "van_ban": income["text"]}
        store.save(r["ma"], record)
        state.pop(key, None)
        store.save_state(state)
        read += 1
    return {"read": read, "errors": errors, "skipped": skipped, "pending": len(todo) - tried} | ({"dang_doc": reading} if reading else {})


def _rows(part: dict, review: bool) -> list[dict]:
    years = []
    for nam, y in sorted(part.items(), reverse=True):
        row = {"nam": nam, "tieu_de": y.get("tieu_de"), "nguon": y.get("nguon"), "pages": y.get("trang") or [], "kind": None,
               "emphasis": False, "going_concern": False, "quote": None, "missing": None}
        if not y.get("van_ban"):
            read = y.get("so_trang_doc") or 0
            noun = "báo cáo soát xét" if review else "báo cáo kiểm toán"
            row["missing"] = (f"Không thấy {noun} trong {read} trang đầu" if read >= PAGES
                              else f"Tệp nguồn chỉ có {read} trang, không có {noun}")
        else:
            row.update(classify(y["van_ban"], review=review))
            if row["kind"] is None:
                row["missing"] = ("Không nhận ra loại kết luận trong báo cáo soát xét" if review else
                                  "Không nhận ra loại ý kiến trong báo cáo kiểm toán") + " (chữ đọc bằng OCR có thể mờ)"
        if not review:
            row["loi_nhuan"] = _profit_row(y)
            row["ket_thuc"] = report_year_end(y, nam)  # Lợi nhuận đối chiếu theo năm tài chính (23/12/2026)
        row["restated"] = restated(y)  # the half-year's too (Đọc trọn BCTC bán niên, 21/12/2026)
        row["restated_full"] = restated_full(y.get("toan_van"))
        years.append(row)
    return years


def _profit_row(y: dict) -> dict | None:
    """The year's audited profit after tax worked out from its kept income statement pages, or why not; None when read before they
    were kept (the next 20:00 run reads the file again)."""
    if "kqkd" not in y:
        return None
    kept = y["kqkd"]
    if not kept.get("van_ban"):
        return {"value": None, "unit": None, "page": None, "line": None,
                "missing": f"Không thấy trang báo cáo kết quả kinh doanh trong {y.get('so_trang_doc') or 0} trang đầu"}
    found = audited_profit(kept["van_ban"])
    if found["value"] is None:
        return {"value": None, "unit": None, "page": None, "line": None,
                "missing": f"Không nhận ra dòng lợi nhuận sau thuế (trang {kept['trang'][0]}, chữ đọc bằng OCR có thể mờ)"}
    return {"value": found["value"], "unit": found["unit"], "page": kept["trang"][found["page"]], "line": found["line"], "missing": None}


# EPS cùng cơ sở (bài Chỉ số sinh lợi HPG, owner 22/12/2026): VNDirect's EPS of each year is on that year's share count, so two years
# around a bonus issue do not compare; the audited income statement prints this year's basic EPS beside the year before as the company
# restated it. The basic line only (OCR has been seen to misread the diluted one); this year's figure must be VNDirect's of the year.
_EPS_BASIC = re.compile(r"lai co ban tren (?:moi )?co phieu")
EPS_SPREAD = 3  # as canh_bao_eps of eps_co_tuc
_EPS_FIGURE = re.compile(r"(?<![\w.,])(\(\d{1,3}(?:\.\d{3})*\)|-?\d{1,3}(?:\.\d{3})*)(?![\w.,])")


def _eps_figures(text: str) -> list[int]:
    return [int(-int(re.sub(r"\D", "", t)) if t.startswith(("(", "-")) else int(re.sub(r"\D", "", t))) for t in _EPS_FIGURE.findall(text)]


def audited_eps(texts: list[str]) -> dict:
    """The last two figures after the basic EPS label (on its line, or the next when the label stands alone): this year and the year
    before; thousands with a point, a loss in brackets; the page (0-based) and the line read. None when fewer than two figures."""
    for k, text in enumerate(texts):
        lines = text.splitlines()
        for i, line in enumerate(lines):
            label = _EPS_BASIC.search(plain(line))
            if not label:
                continue
            shown = " ".join(line.split())
            figures = _eps_figures(_after_label(line))
            if not figures and i + 1 < len(lines):
                figures, shown = _eps_figures(lines[i + 1]), f"{shown} {' '.join(lines[i + 1].split())}"
            if len(figures) >= 2:
                return {"now": figures[-2], "before": figures[-1], "page": k, "line": shown}
            return {"now": None, "before": None, "page": k, "line": shown}
    return {"now": None, "before": None, "page": None, "line": None}


def _after_label(line: str) -> str:
    """The part of a printed line after the basic EPS label; the label is found on the folded line, which keeps the letters' places."""
    folded = plain(line)
    label = _EPS_BASIC.search(folded)
    return line[label.end():] if label and len(folded) == len(line) else re.split(r"(?i)phi\S*u", line, maxsplit=1)[-1]


def eps_same_basis(record: dict | None, eps_by_year: dict[str, str]) -> dict[str, dict]:
    """Each kept year's basic EPS growth on the company's own share basis, or why not; years read before their income statement pages
    were kept are left out (the next 20:00 run reads them)."""
    out = {}
    for year, y in ((record or {}).get("years") or {}).items():
        if "kqkd" not in y:
            continue
        kept, row = y["kqkd"], {"eps": None, "eps_before": None, "growth": None, "page": None, "line": None, "missing": None}
        out[year] = row
        if not kept.get("van_ban"):
            row["missing"] = f"Không thấy trang báo cáo kết quả kinh doanh trong {y.get('so_trang_doc') or 0} trang đầu"
            continue
        found = audited_eps(kept["van_ban"])
        page = kept["trang"][found["page"]] if found["page"] is not None and found["page"] < len(kept.get("trang") or []) else None
        row.update(page=page, line=found["line"])
        if found["now"] is None:
            row["missing"] = (f"Không đọc được hai số của dòng lãi cơ bản trên cổ phiếu (trang {page})" if found["line"]
                              else f"Không thấy dòng lãi cơ bản trên cổ phiếu (trang {kept['trang'][0] if kept.get('trang') else '?'})")
            continue
        vndirect = eps_by_year.get(year)
        if vndirect is None:
            row["missing"] = f"Chưa có EPS VNDirect của năm {year} để đối chiếu"
            continue
        if Decimal(str(vndirect)) != found["now"]:
            row["missing"] = (f"EPS đọc trên trang {page} ({_dots(found['now'])} đ) khác EPS VNDirect của năm ({_dots(int(Decimal(str(vndirect))))} đ): "
                              "có thể chữ OCR mờ, không dùng")
            continue
        row.update(eps=found["now"], eps_before=found["before"])
        if found["before"] <= 0:
            row["missing"] = f"Năm trước lỗ hoặc bằng 0 ({_dots(found['before'])} đ): không tính tăng trưởng"
            continue
        prior = eps_by_year.get(str(int(year) - 1))
        if prior is None:
            row["missing"] = f"Chưa có EPS VNDirect của năm {int(year) - 1} để đối chiếu"
            continue
        prior = Decimal(str(prior))
        if prior <= 0 or not prior / EPS_SPREAD <= found["before"] <= prior * EPS_SPREAD:  # a restatement for a bonus issue is never threefold
            row["missing"] = (f"EPS năm trước trên trang {page} ({_dots(found['before'])} đ) lệch EPS VNDirect năm {int(year) - 1} "
                              f"({_dots(int(prior))} đ) quá 3 lần: có thể chữ OCR mờ, không dùng")
            continue
        row["growth"] = str(((Decimal(found["now"]) - found["before"]) / found["before"]).quantize(Decimal("0.0001"), ROUND_HALF_UP))
    return out


def restated(y: dict) -> dict | None:
    """Where the year's kept pages (the auditor's report, then the income statement) say the comparative figures were restated: the
    first such line as printed, joined to the line above when it is only "(trình bày lại)", and its page; None when no page was kept."""
    kept = list(zip(y.get("trang") or [], y.get("van_ban") or []))
    kept += list(zip((y.get("kqkd") or {}).get("trang") or [], (y.get("kqkd") or {}).get("van_ban") or []))
    if not kept:
        return None
    for page, text in kept:
        line = _first_line(text, _RESTATED)
        if line:
            return {"found": True, "page": page, "line": line}
    return {"found": False, "page": None, "line": None}


def _first_line(text: str, pattern: re.Pattern) -> str | None:
    """The first line of the page matching, as printed, joined to the line above when it is only "(trình bày lại)"."""
    lines = [" ".join(line.split()) for line in text.splitlines()]
    lines = [line for line in lines if line]
    for i, line in enumerate(lines):
        if pattern.search(plain(line)):
            if i and line.startswith("(") and len(line) < 40:
                line = f"{lines[i - 1]} {line}"
            return line[:LINE_CHARS]
    return None


def _words(text: str) -> str:
    return " ".join(plain(text).split())


def comparative_pages(pages: list[str]) -> dict:
    """The pages of a whole file that say the comparative figures were restated, and the "Số liệu so sánh" note with the page after it,
    1-based, verbatim, at most KEEP_PAGES."""
    keep = set()
    for i, page in enumerate(pages):
        w = _words(page)
        if _FULL.search(w):
            keep.add(i)
        if _NOTE.search(w):
            keep.update(j for j in (i, i + 1) if j < len(pages))
    chosen = sorted(keep)[:KEEP_PAGES]
    return {"trang": [i + 1 for i in chosen], "van_ban": [pages[i] for i in chosen]}


def restated_full(kept: dict | None) -> dict | None:
    """What the whole file says: the pages restating figures other than the earnings per share (a page naming the earnings per share
    counts as that, the income statement's column title included), the first lines quoted, and the Số liệu so sánh note from its heading;
    None when the file was not read whole."""
    if kept is None:
        return None
    pages, eps, lines, note = [], [], [], None
    texts = dict(zip(kept.get("trang") or [], kept.get("van_ban") or []))
    for page, text in texts.items():
        w = _words(text)
        if note is None and (m := _NOTE.search(w)):
            folded, where = _folded_with_map(text)
            at = _NOTE.search(folded)
            start = where[at.start(1)] if at else 0
            more = [texts[page + 1]] if page + 1 in texts else []
            note = {"pages": [page] + ([page + 1] if more else []), "text": " ".join(" ".join([text[start:], *more]).split())[:NOTE_CHARS]}
        if not _FULL.search(w):
            continue
        if _EPS.search(w):
            eps.append(page)
            continue
        pages.append(page)
        if len(lines) < LINES_SHOWN and (line := _first_line(text, _FULL)):
            lines.append({"page": page, "line": line})
    return {"beyond_eps": bool(pages), "pages": pages, "eps_pages": eps, "lines": lines, "note": note, "so_trang": kept.get("so_trang"),
            "dieu_chinh": adjustment_table(list(texts), list(texts.values()))}


def _figure(token: str) -> int:
    if token == "-":
        return 0
    value = int(re.sub(r"[^0-9]", "", token))
    return -value if token.startswith("(") or token.startswith("-") else value


def adjustment_table(pages: list[int], texts: list[str]) -> dict | None:
    """The equity, retained earnings and profit rows of a restatement table (what was shown, the adjustment, what is shown now), as
    printed in the unit a page states, each only when it adds up; the watched rows that do not add up are named (unread). None when no
    page has the table's header."""
    rows, unread, unit, seen, table = [], [], None, set(), False
    for page, text in zip(pages, texts):
        folded = _words(text)
        if unit is None and (m := _UNIT.search(folded)):
            unit = UNITS[m.group(1)]
        if not (_TABLE_OLD.search(folded) and _TABLE_ADJ.search(folded)):
            continue
        table = True
        for line in text.splitlines():
            found = list(_FIGURE.finditer(line))
            if len(found) < 3:
                continue
            label = _LABEL_JUNK.sub("", line[:found[-3].start()]).strip(" |:_")
            plain_label = _words(label)
            if not label or "no phai tra" in plain_label:
                continue
            key = next((k for k, rule in ADJUSTED if rule.search(plain_label)), None)
            if key is None or key in seen:
                continue
            old, adj, new = (_figure(m.group(0)) for m in found[-3:])
            if old + adj != new:
                unread.append({"label": label, "page": page})
                continue
            seen.add(key)
            rows.append({"key": key, "label": label, "old": str(old), "adj": str(adj), "new": str(new), "page": page})
    return {"unit": unit, "rows": rows, "unread": unread} if table else None


TOLD = ("alerts", "restatement-tables.json")
UNIT_WORDS = {1: "đồng", 1000: "nghìn đồng", 1_000_000: "triệu đồng"}


def _dots(value: int) -> str:
    return ("−" if value < 0 else "") + f"{abs(value):,}".replace(",", ".")


def restatement_note_run(root: Path, *, held: set[str], send) -> dict:
    """Báo bảng điều chỉnh (owner, 21/12/2026): the held tickers' latest whole-read statements whose adjustment table gave rows that add
    up, not told yet, in one note; marked only once sent."""
    told_path = Path(root).joinpath(*TOLD)
    told = set(json.loads(told_path.read_text(encoding="utf-8"))) if told_path.is_file() else set()
    store, fresh = AuditStore(Path(root) / DIR), []
    for ma in sorted(held):
        record = store.read(ma) or {}
        for part, nam in latest_reports(record):
            kept = record[part][nam].get("toan_van")
            full = restated_full(kept)
            table = (full or {}).get("dieu_chinh") or {}
            if not full or not full["beyond_eps"] or not table.get("rows"):
                continue
            key = f"{ma}|{PARTS[part][0]}{nam}|{kept.get('lay_luc')}"
            if key in told:
                continue
            rows = "; ".join(f"{r['label']} {_dots(int(r['old']))} → {_dots(int(r['new']))} "
                             f"({'+' if int(r['adj']) > 0 else ''}{_dots(int(r['adj']))}, trang {r['page']})" for r in table["rows"])
            fresh.append((key, f"{ma} {PARTS[part][1]} {nam} ({UNIT_WORDS.get(table['unit'], 'đơn vị trang không ghi')}): {rows}"))
    if not fresh:
        return {"new": 0, "sent": False}
    note = "\n".join(["BCTC trình bày lại có bảng điều chỉnh", *(t for _, t in fresh),
                      "Chỉ dòng cộng khớp, số in trong bảng; xem Chất lượng báo cáo (P/B tính lại, thuyết minh số liệu so sánh)."])
    if not send(note):
        return {"new": len(fresh), "sent": False}
    told_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = told_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(sorted(told | {k for k, _ in fresh}), ensure_ascii=False), encoding="utf-8")
    tmp.replace(told_path)
    return {"new": len(fresh), "sent": True}


PARTS = {"years": ("", "BCTC năm"), "ban_nien": ("6T", "BCTC bán niên 6 tháng")}


def latest_reports(record: dict | None) -> list[tuple[str, str]]:
    """(part, year) of the latest annual statements and, when newer (6 months of a later year), the latest reviewed half-year (Đọc trọn
    BCTC bán niên, owner 21/12/2026)."""
    years, halves = (record or {}).get("years") or {}, (record or {}).get("ban_nien") or {}
    out = [("years", max(years))] if years else []
    if halves and (not years or max(halves) > max(years)):
        out.append(("ban_nien", max(halves)))
    return out


def _full_due(record: dict | None) -> list[tuple[str, str]]:
    """The latest reports whose kept pages say restated and whose whole file has not been read."""
    return [(part, nam) for part, nam in latest_reports(record)
            if "toan_van" not in (y := record[part][nam]) and (restated(y) or {}).get("found") and y.get("nguon")]


def sync_comparative_notes(data_dir: Path, symbols: list[str], *, get_text, get_bytes, read_all, now, clock=None, sleep=None,
                           max_files: int = FULL_FILES, budget_seconds: float = FULL_SECONDS, file_seconds: float = FULL_FILE_SECONDS) -> dict:
    """Read whole, within the budget, the latest annual file of each ticker whose comparative column says restated, then the newer
    half-year's (latest_reports); read_all(bytes) ->
    every page's text. Kept as "toan_van" of that year; a file failing is tried on three nights, then named in "da_bo"; one that raises
    StillReading (new pages read, more left) goes on the next night, uses up no try and is told in "dang_doc"."""
    import time

    from investment_agent.insights.whole_file import StillReading, why
    clock, sleep = clock or time.monotonic, sleep or time.sleep
    start = clock()
    store = AuditStore(Path(data_dir) / DIR)
    state, robots, errors, skipped, todo = store.state(), {}, {}, {}, []
    reading, given_up = {}, []
    for ma in symbols:
        if not _SYMBOL.fullmatch(ma or ""):
            continue
        for part, nam in _full_due(store.read(ma)):
            seen = state.get(f"{ma}/TV{PARTS[part][0]}{nam}") or {}
            if seen.get("skipped") or seen.get("attempts", 0) >= MAX_ATTEMPTS:
                given_up.append(f"{ma} trọn {PARTS[part][0]}{nam}")
                continue
            todo.append((ma, part, nam))
    todo.sort(key=lambda t: t[1] != "years")  # the annual files first, the half-years after (owner, 21/12/2026)
    read, tried = 0, 0
    for ma, part, nam in todo:
        if tried >= max_files or budget_seconds - (clock() - start) < file_seconds:
            break
        tried += 1
        record = store.read(ma)
        tag = PARTS[part][0]
        url, key, label = record[part][nam]["nguon"], f"{ma}/TV{tag}{nam}", f"{ma} trọn {tag}{nam}"
        if not _robots(url, get_text, robots):
            skipped[label] = ROBOTS_NO
            continue
        entry = state.setdefault(key, {"nguon": url})
        entry["attempts"] = entry.get("attempts", 0) + 1
        store.save_state(state)
        from .statement_text import read_text
        whole = read_text(data_dir, ma, nam) if part == "years" else None  # Kho toàn văn BCTC (21/12/2026): no OCR again
        try:
            if whole is not None and whole.get("nguon") == url:
                pages = whole["trang"]
            else:
                data = get_bytes(url)
                if len(data) > MAX_BYTES:
                    entry["skipped"] = skipped[label] = "tệp quá 30 MB"
                    store.save_state(state)
                    continue
                pages = [unicodedata.normalize("NFC", p) for p in read_all(data)]
                sleep(1)
        except StillReading as exc:
            entry["attempts"] -= 1
            store.save_state(state)
            reading[label] = str(exc)
            sleep(1)
            continue
        except Exception as exc:  # noqa: BLE001 - one file failing never stops the others
            errors[label] = why(exc)
            sleep(1)
            continue
        record = store.read(ma)
        record[part][nam]["toan_van"] = {**comparative_pages(pages), "so_trang": len(pages), "lay_luc": now.isoformat()}
        store.save(ma, record)
        state.pop(key, None)
        store.save_state(state)
        read += 1
    return {"read": read, "errors": errors, "skipped": skipped, "pending": len(todo) - tried} | (
        {"dang_doc": reading} if reading else {}) | ({"da_bo": given_up} if given_up else {})


# Ghi chú năm tài chính (owner, 23/12/2026): the end of the company's own financial year, from the stored annual pages ("cho năm tài chính
# kết thúc ngày 30 tháng 6 năm 2024", "cho năm kết thúc ngày 31/12/2025"); VNDirect's years are calendar years, four quarters added up
_YEAR_END = re.compile(r"n[aă]m\s+(?:t[aà]i\s+ch[ií]nh\s+)?k[eế]t\s+th[uú]c\s+(?:v[aà]o\s+)?ng[aà]y\s*(\d{1,2})(?:\s*th[aá]ng\s*|\s*[/.-]\s*)(\d{1,2})",
                       re.IGNORECASE)


def fiscal_year_end(record: dict | None) -> dict | None:
    """{"ngay", "thang", "nam"}: the end the newest stored annual report names, None when no page names it."""
    for nam in sorted(((record or {}).get("years") or {}), reverse=True):
        y = record["years"][nam] or {}
        for text in (y.get("van_ban") or []) + ((y.get("kqkd") or {}).get("van_ban") or []):
            for m in _YEAR_END.finditer(unicodedata.normalize("NFC", text or "")):
                day, month = int(m[1]), int(m[2])
                if 1 <= day <= 31 and 1 <= month <= 12:
                    return {"ngay": day, "thang": month, "nam": nam}
    return None


_DATED_YEAR_END = re.compile(_YEAR_END.pattern + r"(?:\s*n[aă]m\s*|\s*[/.-]\s*)(\d{4})", re.IGNORECASE)


def report_year_end(y: dict, nam: str) -> dict | None:
    """The end of one stored annual report's own year: the latest dated end its pages name (an earlier one is the comparative year's),
    in the year CafeF files it under or the next (CafeF files a year not ending 31/12 under the year it starts in, or ends in)."""
    found = []
    for text in (y.get("van_ban") or []) + ((y.get("kqkd") or {}).get("van_ban") or []):
        for m in _DATED_YEAR_END.finditer(unicodedata.normalize("NFC", text or "")):
            day, month, year = int(m[1]), int(m[2]), int(m[3])
            if 1 <= day <= 31 and 1 <= month <= 12 and str(nam).isdigit() and year in (int(nam), int(nam) + 1):
                found.append((year, month, day))
    if not found:
        return None
    year, month, day = max(found)
    return {"ngay": day, "thang": month, "nam": year}


def _text_year_end(text: dict | None) -> dict | None:
    """The date most often named as the year's end across a whole statement kept (data/bctc-text), OCR slips outvoted."""
    seen: dict[tuple[int, int], int] = {}
    for page in (text or {}).get("trang") or []:
        for m in _YEAR_END.finditer(unicodedata.normalize("NFC", page or "")):
            day, month = int(m[1]), int(m[2])
            if 1 <= day <= 31 and 1 <= month <= 12:
                seen[(day, month)] = seen.get((day, month), 0) + 1
    if not seen:
        return None
    day, month = max(seen, key=lambda k: (seen[k], k == (31, 12)))
    return {"ngay": day, "thang": month, "nam": str(text.get("nam"))}


_TEXT_CACHE: dict[tuple[str, str], tuple[tuple, dict | None]] = {}


def stored_fiscal_year_end(data_dir: Path, symbol: str, record: dict | None = None) -> dict | None:
    """fiscal_year_end of the stored audit pages, else of the latest whole statement kept (Kho toàn văn BCTC); None when neither names it."""
    if not _SYMBOL.fullmatch(symbol or ""):
        return None
    found = fiscal_year_end(record if record is not None else AuditStore(Path(data_dir) / DIR).read(symbol))
    if found is not None:
        return found
    folder = Path(data_dir) / "bctc-text" / symbol
    files = sorted(folder.glob("*.json.gz")) if folder.is_dir() else []
    if not files:
        return None
    stamp = (files[-1].name, files[-1].stat().st_mtime_ns)
    cached = _TEXT_CACHE.get((str(data_dir), symbol))
    if cached and cached[0] == stamp:
        return cached[1]
    from .statement_text import read_text
    out = _text_year_end(read_text(Path(data_dir), symbol, files[-1].name[:4]))
    _TEXT_CACHE[(str(data_dir), symbol)] = (stamp, out)
    return out


def fiscal_note(end: dict | None) -> str | None:
    """The note for a company whose own year does not end on 31/12; None when it does or when no page names it."""
    if not end or (end["ngay"], end["thang"]) == (31, 12):
        return None
    return (f"Năm ở đây là năm dương lịch của VNDirect (cộng 4 quý, đến 31/12); BCTC năm đã kiểm toán của mã kết thúc ngày "
            f"{end['ngay']:02d}/{end['thang']:02d} (đọc từ BCTC năm {end['nam']}), nên số năm không trùng số trên BCTC kiểm toán.")


def audit_view(record: dict | None) -> dict:
    """The years read, newest first, each with its opinion worked out (or why not), how many years in a row up to the newest were
    qualified, and the half-year review conclusions read (ban_nien), newest first."""
    years = _rows((record or {}).get("years") or {}, False)
    streak = 0
    for i, row in enumerate(years):
        if row["kind"] != "ngoai_tru" or (i and int(years[i - 1]["nam"]) - int(row["nam"]) != 1):
            break
        streak += 1
    return {"years": years, "qualified_streak": streak, "ban_nien": _rows((record or {}).get("ban_nien") or {}, True),
            "fiscal_year_end": fiscal_year_end(record)}


_CACHE: dict[tuple[str, str], tuple[int, dict]] = {}


def stored_audit_view(data_dir: Path, symbol: str) -> dict:
    """audit_view of data/audit-opinions/<MÃ>.json, worked out again only when the file changed."""
    store = AuditStore(Path(data_dir) / DIR)
    try:
        path = store._path(symbol)
        stamp = path.stat().st_mtime_ns
    except (ValueError, OSError):
        return {"years": [], "qualified_streak": 0, "ban_nien": [], "fiscal_year_end": stored_fiscal_year_end(data_dir, symbol, {})}
    cached = _CACHE.get((str(data_dir), symbol))
    if cached and cached[0] == stamp:
        out = cached[1]
    else:
        out = audit_view(store.read(symbol))
        _CACHE[(str(data_dir), symbol)] = (stamp, out)
    # no audit page names the year's end: the whole statement kept (Ghi chú năm tài chính, 23/12/2026), cached by its own file
    return out if out["fiscal_year_end"] is not None else {**out, "fiscal_year_end": stored_fiscal_year_end(data_dir, symbol, {})}
