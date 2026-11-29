"""Thuyết minh gián tiếp (owner, 29/11/2026; docs/superpowers/specs/2026-11-29-thuyet-minh-gian-tiep-design.md): the notes on
commitments and contingencies and on related parties in the financial statements read on this machine (market/filings.py), found by
their numbered capital headings ("31 . CÁC KHOẢN MỤC NGOÀI BẢNG …", "33. NGHIỆP VỤ VỚI CÁC BÊN LIÊN QUAN"). The same words in the
accounting policies ("2.37 Các bên liên quan") and in table rows ("5 Các cam kết khác 32.319.442") are not headings. Text is kept as
read, OCR mistakes included; nothing is extracted, summarised or sent anywhere.
"""

import re

from .filings import plain

MAX_CHARS = 12000
DOCUMENTS = 3
TOPICS = ("commitments", "related")
_HEAD = re.compile(r"^\s*(\d{1,2})\s*[.,]?\s*(?=[^\W\d_])(.+)$")
_AMOUNT = re.compile(r"\d{1,3}(?:[.,]\d{3})+")
_CONTINUED = re.compile(r"\(\s*ti[eế]p\s*theo\s*\)", re.I)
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
                     "pages": r.get("so_trang"), "sections": sections, "missing": [t for t in TOPICS if t not in found]})
        if len(docs) == DOCUMENTS:
            break
    return {"documents": docs}
