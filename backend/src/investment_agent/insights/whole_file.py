"""A whole filing's text, read over several runs when one runs out of time (owner, 27/12/2026).

VIC's half-year 2026 statements (132 scanned pages) take 192 s and HAH's (66) 56 s on an idle machine, but on 25 and 26/12/2026 they ran out
of their 280 s while verify.ps1 held every core; the pages read were thrown away and after three tries VIC was left for good. The pages
read are now kept (data/bctc-text/_dang-doc/, by the file's own bytes, so a file replaced at
its source starts afresh) until the file is whole. Text as read, public filings only.
"""

import gzip
import hashlib
import json
from pathlib import Path

ENOUGH = 0.9  # a tenth of the scanned pages may have no words (blank backs, stamps)
FOLDER = Path("bctc-text") / "_dang-doc"


class StillReading(RuntimeError):
    """Time ran out, but this run read pages it did not have: the next one goes on from there."""


def _kept(path: Path) -> dict[int, str]:
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return {int(i): text for i, text in json.load(f).items()}
    except (OSError, EOFError, ValueError, AttributeError):
        return {}  # none yet, or damaged: read from the start


def _keep(path: Path, texts: dict[int, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(texts, f, ensure_ascii=False)
    tmp.replace(path)


def read_whole(data: bytes, *, read, seconds: float, folder: Path, max_pages: int | None = None, enough: float = ENOUGH) -> list[str]:
    """Every page's text, a scanned page by OCR (read) within the seconds given. Raises StillReading when more is left but new pages were
    read and kept, RuntimeError when this run read nothing new. A page time ran out on is always read later; of the pages OCR did look at,
    a share under enough with words is a failure. max_pages: the first pages only (Ý kiến kiểm toán)."""
    from investment_agent.insights import ocr, pdf
    from investment_agent.market.audit_opinions import STAMP_CHARS
    pages = [p if len(p.strip()) >= STAMP_CHARS else "" for p in pdf.pages_or_blank(data, max_pages=max_pages or 2000)]
    scanned = frozenset(i for i, text in enumerate(pages) if ocr.needs_ocr(text))
    path = Path(folder) / f"{hashlib.sha256(data).hexdigest()}{f'-{max_pages}' if max_pages else ''}.json.gz"
    texts = {i: text for i, text in _kept(path).items() if i in scanned}
    new, notes, late = frozenset(), [], set()
    if left := scanned - texts.keys():
        out, new, notes = ocr.with_ocr(data, pages, read=read, max_pages=2000, max_seconds=seconds, only=left, late=late)
        texts |= {i: out[i] for i in new}
    if late or (scanned and not texts) or len(texts) < enough * len(scanned):
        so_far = f"đã đọc {len(texts)}/{len(scanned)} trang dạng ảnh"
        if new:
            _keep(path, texts)
            raise StillReading(so_far)
        raise RuntimeError(f"{so_far}, lượt này không đọc thêm được trang nào: {notes[0] if notes else ''}")
    path.unlink(missing_ok=True)
    return [texts.get(i, text) for i, text in enumerate(pages)]


def why(exc: Exception) -> str:
    """How a failed file is reported: the kind of error, with the reason in words when the reader gave one."""
    kind = f"error:{type(exc).__name__}"
    return f"{kind}: {exc}" if isinstance(exc, RuntimeError) and str(exc) else kind
