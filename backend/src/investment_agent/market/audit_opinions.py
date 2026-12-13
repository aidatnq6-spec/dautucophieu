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


def _page_words(text: str) -> str:
    return " ".join(plain(text).split())


def audit_section(pages: list[str]) -> dict | None:
    """The auditor's report: from the page with the auditor's responsibilities (failing that, the auditor's opinion heading, then a
    long page titled as the independent auditor's report) to AFTER pages after it, 1-based; None when none is there."""
    words = [_page_words(p) for p in pages]
    for found in (lambda w: _ANCHOR.search(w), lambda w: _FALLBACK.search(w), lambda w: len(w) >= TITLE_CHARS and _TITLE.search(w)):
        at = next((i for i, w in enumerate(words) if found(w)), None)
        if at is not None:
            end = min(len(pages), at + AFTER + 1)
            return {"pages": list(range(at + 1, end + 1)), "text": pages[at:end]}
    return None


def _quote(text: str, where: list[int], pos: int) -> str:
    piece = " ".join(text[where[pos]:].split())
    return piece[:QUOTE] + ("…" if len(piece) > QUOTE else "")


def _heading(folded: str, pattern: re.Pattern) -> int | None:
    """The opinion heading: the first match followed by its paragraph ("Theo ý kiến …", "Chúng tôi …"), else the first that is not
    the basis paragraph's title ("Cơ sở của ý kiến …") or a mention before it, else the first match."""
    found = [m for m in pattern.finditer(folded)]
    if not found:
        return None
    titled = [m.start() for m in found if not _BASIS.search(folded[max(0, m.start() - 20):m.start()])]
    led = [p for p, m in zip([m.start() for m in found], found) if _LEADS.search(folded[m.end():m.end() + 40])]
    return (led or titled or [found[0].start()])[0]


def classify(texts: list[str]) -> dict:
    """The kind of opinion in the auditor's report pages, whether it has an emphasis of matter or a doubt on going concern, and the
    opinion paragraph as read (QUOTE characters)."""
    text = " ".join(unicodedata.normalize("NFC", t) for t in texts)
    folded, where = _folded_with_map(text)
    folded = _DENIED.sub(lambda m: " " * len(m.group()), folded)
    kind, at = None, None
    for name, pattern in _KINDS:
        at = _heading(folded, pattern)
        if at is not None:
            kind = name
            break
    if kind is None:
        for pattern in _CLEAN:
            at = _heading(folded, pattern)
            if at is not None:
                kind = "chap_nhan"
                break
    return {"kind": kind, "emphasis": bool(_EMPHASIS.search(folded)), "going_concern": bool(_GOING.search(folded)),
            "quote": _quote(text, where, at) if at is not None else None}


def annual_reports(rows: list[dict]) -> list[dict]:
    """CafeF's audited annual statements ("CN/<year>") of the YEARS latest years, one a year: consolidated first."""
    by_year: dict[str, list[dict]] = {}
    for row in rows:
        m = re.fullmatch(r"CN/(\d{4})", str(row.get("Time") or "").strip())
        link, name = str(row.get("Link") or "").split("?")[0], str(row.get("Name") or "").strip()
        if not m or not link.lower().endswith(".pdf") or "kiem toan" not in plain(name):
            continue
        by_year.setdefault(m[1], []).append({"nam": m[1], "url": link, "nhan": name})
    out = []
    for year in sorted(by_year, reverse=True)[:YEARS]:
        out.append(sorted(by_year[year], key=lambda r: is_parent_only(r["nhan"]))[0])
    return out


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


def _due(record: dict | None, year: int) -> bool:
    """Whether to list the ticker's statements tonight: fewer than YEARS years kept, or last year's report not read yet."""
    years = (record or {}).get("years") or {}
    return len(years) < YEARS or max(years) < str(year - 1)


def sync_audit_opinions(data_dir: Path, symbols: list[str], *, get_text, get_bytes, read_pdf, now, clock=None, sleep=None,
                        max_files: int = 30, budget_seconds: float = 1200, file_seconds: float = 90) -> dict:
    """Read up to max_files audited annual statements not read yet, the latest year of every ticker first, within the time budget;
    read_pdf(bytes) -> the texts of the first PAGES pages. A year read is kept even without an auditor's report found (said when shown);
    a file failing is tried again on three nights, a file over 30 MB never."""
    import time
    clock, sleep = clock or time.monotonic, sleep or time.sleep
    start = clock()
    store = AuditStore(Path(data_dir) / DIR)
    state, robots, todo, errors, skipped = store.state(), {}, [], {}, {}
    for ma in symbols:
        if not _SYMBOL.fullmatch(ma or "") or not _due(store.read(ma), now.year):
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
        kept = ((store.read(ma) or {}).get("years") or {})
        for r in annual_reports(rows):
            key = f"{ma}/{r['nam']}"
            seen = state.get(key) or {}
            if r["nam"] in kept or seen.get("skipped") or seen.get("attempts", 0) >= MAX_ATTEMPTS:
                continue
            if not _robots(r["url"], get_text, robots):
                skipped[f"{ma} {r['nam']}"] = ROBOTS_NO
                continue
            todo.append({**r, "ma": ma, "trang_nguon": url})
    todo.sort(key=lambda r: r["nam"], reverse=True)
    read, tried = 0, 0
    for r in todo:
        if tried >= max_files or budget_seconds - (clock() - start) < file_seconds:
            break
        tried += 1
        key = f"{r['ma']}/{r['nam']}"
        entry = state.setdefault(key, {"nguon": r["url"]})
        entry["attempts"] = entry.get("attempts", 0) + 1
        store.save_state(state)
        try:
            data = get_bytes(r["url"])
            if len(data) > MAX_BYTES:
                entry["skipped"] = skipped[f"{r['ma']} {r['nam']}"] = "tệp quá 30 MB"
                store.save_state(state)
                continue
            pages = [unicodedata.normalize("NFC", p) for p in read_pdf(data)][:PAGES]
        except Exception as exc:  # noqa: BLE001 - one file failing never stops the others
            errors[f"{r['ma']} {r['nam']}"] = f"error:{type(exc).__name__}"
            continue
        section = audit_section(pages) or {"pages": [], "text": []}
        record = store.read(r["ma"]) or {"ma": r["ma"], "years": {}}
        record["years"][r["nam"]] = {"tieu_de": r["nhan"], "nguon": r["url"], "trang_nguon": r["trang_nguon"], "lay_luc": now.isoformat(),
                                     "so_trang_doc": len(pages), "trang": section["pages"], "van_ban": section["text"]}
        store.save(r["ma"], record)
        state.pop(key, None)
        store.save_state(state)
        read += 1
    return {"read": read, "errors": errors, "skipped": skipped, "pending": len(todo) - tried}


def audit_view(record: dict | None) -> dict:
    """The years read, newest first, each with its opinion worked out (or why not), and how many years in a row up to the newest were
    qualified."""
    years = []
    for nam, y in sorted(((record or {}).get("years") or {}).items(), reverse=True):
        row = {"nam": nam, "tieu_de": y.get("tieu_de"), "nguon": y.get("nguon"), "pages": y.get("trang") or [], "kind": None,
               "emphasis": False, "going_concern": False, "quote": None, "missing": None}
        if not y.get("van_ban"):
            read = y.get("so_trang_doc") or 0
            row["missing"] = (f"Không thấy báo cáo kiểm toán trong {read} trang đầu" if read >= PAGES
                              else f"Tệp nguồn chỉ có {read} trang, không có báo cáo kiểm toán")
        else:
            row.update(classify(y["van_ban"]))
            if row["kind"] is None:
                row["missing"] = "Không nhận ra loại ý kiến trong báo cáo kiểm toán (chữ đọc bằng OCR có thể mờ)"
        years.append(row)
    streak = 0
    for i, row in enumerate(years):
        if row["kind"] != "ngoai_tru" or (i and int(years[i - 1]["nam"]) - int(row["nam"]) != 1):
            break
        streak += 1
    return {"years": years, "qualified_streak": streak}


_CACHE: dict[tuple[str, str], tuple[int, dict]] = {}


def stored_audit_view(data_dir: Path, symbol: str) -> dict:
    """audit_view of data/audit-opinions/<MÃ>.json, worked out again only when the file changed."""
    store = AuditStore(Path(data_dir) / DIR)
    try:
        path = store._path(symbol)
        stamp = path.stat().st_mtime_ns
    except (ValueError, OSError):
        return {"years": [], "qualified_streak": 0}
    cached = _CACHE.get((str(data_dir), symbol))
    if cached and cached[0] == stamp:
        return cached[1]
    out = audit_view(store.read(symbol))
    _CACHE[(str(data_dir), symbol)] = (stamp, out)
    return out
