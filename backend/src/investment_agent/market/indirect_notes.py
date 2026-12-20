"""Thuyết minh gián tiếp (owner, 29/11/2026; docs/superpowers/specs/2026-11-29-thuyet-minh-gian-tiep-design.md): the notes on
commitments and contingencies and on related parties in the financial statements read on this machine (market/filings.py), found by
their numbered capital headings ("31 . CÁC KHOẢN MỤC NGOÀI BẢNG …", "33. NGHIỆP VỤ VỚI CÁC BÊN LIÊN QUAN"). The same words in the
accounting policies ("2.37 Các bên liên quan") and in table rows ("5 Các cam kết khác 32.319.442") are not headings. Text is kept as
read, OCR mistakes included; nothing is extracted, summarised or sent anywhere.

Tranh chấp, kiện tụng (owner, 11/12/2026; docs/superpowers/specs/2026-12-11-tranh-chap-tiem-tang-design.md): legal_matters quotes the
sentences of the newest statement's commitments note that name a dispute or a lawsuit, for a sign in Chất lượng báo cáo.

Nợ tài trợ chuỗi cung ứng (owner, 18/12/2026; CGBA buổi 5 mục 5.5): supply_finance quotes the lines of the newest statement that name a
deferred letter of credit, UPAS or a factoring payable beside an amount: interest-bearing debt booked in payables rather than borrowing.
"""

import re
from pathlib import Path

from .filings import FilingStore, plain, reading

MAX_CHARS = 12000
DOCUMENTS = 3
TOPICS = ("commitments", "related")
_HEAD = re.compile(r"^\s*(\d{1,2})\s*[.,]?\s*(?=[^\W\d_])(.+)$")
_AMOUNT = re.compile(r"\d{1,3}(?:[.,]\d{3})+")
_CONTINUED = re.compile(r"\(\s*ti[eế]p\s*theo\s*\)", re.I)
_LEGAL = re.compile(r"tranh chap|kien tung|vu kien|khoi kien|bi kien|toa an|trong tai|ban an|boi thuong thiet hai")
_NOT_LEGAL = re.compile(r"giai phong mat bang")
_DENIED = re.compile(r"\bkhong (?:co|phat sinh|xay ra)\b.*(?:" + _LEGAL.pattern + ")")
_SENTENCE_END = re.compile(r"(?<=[.;])\s+")
LEGAL_MATCHES, LEGAL_CHARS, LEGAL_LEAD = 3, 300, 100
_WORDS = {"commitments": ("cam ket", "no tiem tang", "tai san tiem tang", "ngoai bang", "ngoai bao cao tinh hinh tai chinh"),
          "related": ("ben lien quan",)}


def _heading(line: str) -> tuple[str, bool] | None:
    """(the heading's words, whether it is a continuation) for a note heading; None for anything else."""
    m = _HEAD.match(line)
    if not m or _AMOUNT.search(line):
        return None
    words = m.group(2)
    continued = bool(_CONTINUED.search(words))
    letters = [c for c in _CONTINUED.sub("", words) if c.isalpha()]
    if len(letters) < 8 or sum(c.isupper() for c in letters) < 0.7 * len(letters):
        return None
    return words, continued


def _topic(words: str) -> str | None:
    folded = " ".join(plain(words).split())
    return next((t for t in TOPICS if any(w in folded for w in _WORDS[t])), None)


def find_sections(pages: list[str]) -> list[dict]:
    """The notes of TOPICS, each from its heading to the next note heading, across pages (1-based), a "(tiếp theo)" heading of the
    same topic joining the note it continues."""
    sections: list[dict] = []
    current: dict | None = None
    for number, page in enumerate(pages, 1):
        for line in page.splitlines():
            head = _heading(line)
            if head:
                words, continued = head
                topic = _topic(words)
                if continued and current is not None and topic == current["topic"]:
                    if number not in current["pages"]:
                        current["pages"].append(number)
                    continue
                current = None
                if topic:
                    current = {"topic": topic, "heading": line.strip(), "pages": [number], "lines": []}
                    sections.append(current)
                continue
            if current is not None:
                if number not in current["pages"]:
                    current["pages"].append(number)
                current["lines"].append(line)
    out = []
    for s in sections:
        text = "\n".join(s.pop("lines")).strip()
        out.append({**s, "text": text[:MAX_CHARS], "truncated": len(text) > MAX_CHARS})
    return out


def indirect_view(records: list[dict]) -> dict:
    """The DOCUMENTS newest stored financial statements (records newest first, as FilingStore.records gives them), each with its notes
    found and the topics it has no note for."""
    docs = []
    for r in (r for r in records if r.get("loai") == "bctc"):
        sections = find_sections(r.get("trang") or [])
        found = {s["topic"] for s in sections}
        docs.append({"id": r.get("id"), "tieu_de": r.get("tieu_de"), "ngay": r.get("ngay"), "source": r.get("nguon"),
                     "pages": r.get("so_trang"), "sections": sections, "missing": [t for t in TOPICS if t not in found],
                     "reading": reading(r)})
        if len(docs) == DOCUMENTS:
            break
    return {"documents": docs}


def _quote(sentence: str, at: int) -> str:
    """The sentence, or LEGAL_CHARS of it from a word some LEGAL_LEAD characters before the match (an OCR'd table runs on without full
    stops), with … where it was cut."""
    if len(sentence) <= LEGAL_CHARS:
        return sentence
    start = 0 if at <= LEGAL_LEAD else sentence.find(" ", at - LEGAL_LEAD) + 1
    piece = sentence[start:start + LEGAL_CHARS]
    return ("…" if start else "") + piece + ("…" if start + LEGAL_CHARS < len(sentence) else "")


def legal_matters(records: list[dict]) -> dict:
    """The newest of the DOCUMENTS newest stored financial statements with a commitments note, and up to LEGAL_MATCHES of that note's
    sentences naming a dispute or a lawsuit, as read (a long one quoted around the match). Land clearance compensation and denials ("không có tranh chấp")
    are not disputes. {"document": None, "matches": []} when no statement has the note."""
    for r in [r for r in records if r.get("loai") == "bctc"][:DOCUMENTS]:
        sections = [s for s in find_sections(r.get("trang") or []) if s["topic"] == "commitments"]
        if not sections:
            continue
        matches = []
        for section in sections:
            for sentence in _SENTENCE_END.split(" ".join(section["text"].split())):
                words = plain(sentence)
                found = _LEGAL.search(words)
                if found and not _NOT_LEGAL.search(words) and not _DENIED.search(words):
                    matches.append(_quote(sentence, found.start()))
        pages = sorted({n for s in sections for n in s["pages"]})
        return {"document": {"id": r.get("id"), "tieu_de": r.get("tieu_de"), "ngay": r.get("ngay"), "pages": pages},
                "matches": matches[:LEGAL_MATCHES]}
    return {"document": None, "matches": []}


_SUPPLY = re.compile(r"thu tin dung tra cham|\bl\s*/?\s*c tra cham|\bupas\b|bao thanh toan", re.I)
SUPPLY_MATCHES = 3


def supply_finance(records: list[dict]) -> dict:
    """The newest stored financial statement and up to SUPPLY_MATCHES of its lines that name supply-chain financing beside an amount
    (a policy sentence without one, or OCR noise that only contains the letters, is not one), as read; the pages they stand on.
    {"document": None, "matches": []} when no statement is stored."""
    newest = next((r for r in records if r.get("loai") == "bctc"), None)
    if newest is None:
        return {"document": None, "matches": []}
    matches, pages = [], []
    for number, page in enumerate(newest.get("trang") or [], 1):
        for line in page.splitlines():
            if _SUPPLY.search(" ".join(plain(line).split())) and _AMOUNT.search(line):
                matches.append(" ".join(line.split())[:LEGAL_CHARS])
                if number not in pages:
                    pages.append(number)
    return {"document": {"id": newest.get("id"), "tieu_de": newest.get("tieu_de"), "ngay": newest.get("ngay"), "pages": pages},
            "matches": matches[:SUPPLY_MATCHES]}


_LEGAL_CACHE: dict[tuple[str, str], tuple[tuple[int, int], dict]] = {}


def stored_legal_matters(filings_dir: Path, symbol: str) -> dict:
    """legal_matters of the ticker's stored statements (data/filings/<MÃ>/), read again only when the folder changed: the Định giá board
    asks for every watched ticker and the folders hold some 27 MB of page text."""
    folder = Path(filings_dir) / symbol
    try:
        stat = folder.stat()
        key = (stat.st_mtime_ns, sum(1 for _ in folder.iterdir()))
    except OSError:
        return {"document": None, "matches": [], "supply": {"document": None, "matches": []}}
    cached = _LEGAL_CACHE.get((str(filings_dir), symbol))
    if cached and cached[0] == key:
        return cached[1]
    records = FilingStore(Path(filings_dir)).records(symbol)
    out = {**legal_matters(records), "supply": supply_finance(records)}  # Nợ tài trợ chuỗi cung ứng rides along (18/12/2026)
    _LEGAL_CACHE[(str(filings_dir), symbol)] = (key, out)
    return out
