"""Lợi thế thương mại từ BCTC đã lưu (owner, 29/12/2026; docs/superpowers/specs/2026-11-25-loi-the-thuong-mai-design.md): from 2026 (Thông tư
99) VNDirect no longer splits goodwill out; it is inside "Tài sản dài hạn khác" (12680). The company's own balance sheet, read page by page in
data/filings, still has the line (279; 275 at some). Its figure is taken only when, with the company's own "Tài sản dài hạn khác" (274) or alone,
it equals VNDirect's line to the đồng (to the unit the statement is written in); a slip of the OCR breaks the sum, and the figure stays
missing. Kept in data/goodwill-bctc/<MÃ>.json with the document and page; put beside VNDirect's lines when they are read."""

import json
import os
import re
from pathlib import Path

DIR = "goodwill-bctc"
UNITS = (1, 1_000, 1_000_000)  # đồng, nghìn đồng, triệu đồng
_NUMBER = re.compile(r"\d{1,3}(?:[.,]\d{3})+(?!\d)")
_GOODWILL = re.compile(r"l[eo]i th[eê]\S* th\S{2,4}ng mai")  # accents folded; the OCR reads "Lợi thể", "Lợi thê"
_HEADER = re.compile(r"\b2[67]0\b")  # the block "Tài sản dài hạn khác" itself (270; 260 on the form before Thông tư 99): a balance-sheet page


def _amounts(line: str) -> list[int]:
    return [int(re.sub(r"\D", "", m)) for m in _NUMBER.findall(line)]


def find_goodwill(pages: list[str], total: int) -> dict | None:
    """{"so", "khac", "trang"} in đồng: the goodwill line, and the company's other long-term assets when needed, that make up `total` on one
    balance-sheet page. None when no page does, or when two readings differ."""
    from .filings import plain
    found: dict[tuple[int, int], int] = {}
    if total <= 0:
        return None
    for number, page in enumerate(pages, start=1):
        if not _HEADER.search(page):
            continue
        goodwill, other = [], [0]
        for line in page.split("\n"):
            text = plain(line)
            if _GOODWILL.search(text):
                goodwill += _amounts(line)
            elif "tai san dai han khac" in text:
                other += _amounts(line)
        for unit in UNITS:
            for a in goodwill:
                for b in other:
                    if a > 0 and (a + b) * unit == total:
                        found.setdefault((a * unit, b * unit), number)
    if len(found) != 1:
        return None
    (a, b), number = next(iter(found.items()))
    return {"so": str(a), "khac": str(b), "trang": number}


def _path(data_dir: Path, symbol: str) -> Path:
    return Path(data_dir) / DIR / f"{symbol}.json"


def read_goodwill(data_dir: Path, symbol: str) -> dict:
    """{"quarters", "years": {period: {"so", "khac", "tong", "trang", "tai_lieu", "id"}}}; empty when none is kept or the file does not read."""
    try:
        kept = json.loads(_path(data_dir, symbol).read_text(encoding="utf-8"))
        return kept if isinstance(kept, dict) else {}
    except (OSError, ValueError):
        return {}


def with_goodwill(record: dict | None, data_dir: Path, symbol: str, keys: dict[str, str]) -> dict | None:
    """The record with the kept figures in the periods that lack goodwill, while VNDirect's line is still the one they were checked against;
    keys: the record's block → the kept file's. goodwill_bctc names the document and page of each period filled."""
    if not isinstance(record, dict):
        return record
    kept = None
    out, named = dict(record), {}
    for block, source in keys.items():
        rows = record.get(block)
        if not isinstance(rows, dict):
            continue
        for period, row in rows.items():
            if not isinstance(row, dict) or "goodwill" in row or row.get("other_long_item") is None:
                continue
            kept = read_goodwill(data_dir, symbol) if kept is None else kept
            note = (kept.get(source) or {}).get(period)
            if note and note.get("tong") == row["other_long_item"]:
                out[block] = {**out[block], period: {**row, "goodwill": note["so"]}}
                named[period] = {k: note.get(k) for k in ("tai_lieu", "trang")}
    return {**out, "goodwill_bctc": named} if named else record


def sync_goodwill(data_dir: Path, symbols: list[str]) -> dict:
    """Look for the goodwill of each period from 2026 that VNDirect does not split out in the ticker's stored statements; a period found stays
    while VNDirect's line does. {"found": new periods, "kept": all, "missing": periods whose line is not nothing and no statement settles}."""
    from .filings import FilingStore
    from .statements import UNSPLIT_SINCE, StatementStore, drop_unsplit
    store, filings = StatementStore(Path(data_dir) / "statements"), FilingStore(Path(data_dir) / "filings")
    found = total_kept = 0
    missing, errors = {}, {}
    for symbol in symbols:
        try:
            record, before = drop_unsplit(store.read_raw(symbol)), read_goodwill(data_dir, symbol)
            if not record or record.get("kind"):
                continue
            out: dict = {"quarters": {}, "years": {}}
            wanted = []
            for key in out:
                for period, row in (record.get(key) or {}).items():
                    whole = row.get("other_long_item")
                    if int(period[:4]) < UNSPLIT_SINCE or "goodwill" in row or whole is None:
                        continue
                    old = (before.get(key) or {}).get(period)
                    if old and old.get("tong") == whole:
                        out[key][period] = old
                    else:
                        wanted.append((key, period, whole))
            docs = [r for r in filings.records(symbol) if r.get("loai") == "bctc" and (r.get("ngay") or "9999") >= str(UNSPLIT_SINCE)] if wanted else []
            for key, period, whole in wanted:
                note, doc = next(((n, r) for r in docs if (n := find_goodwill(r.get("trang") or [], int(whole.split(".")[0])))), (None, None))
                if note is None:
                    missing.setdefault(symbol, []).append(period)
                    continue
                out[key][period] = {**note, "tong": whole, "tai_lieu": doc.get("tieu_de"), "id": doc.get("id")}
                found += 1
            total_kept += sum(len(v) for v in out.values())
            if out != {k: before.get(k) or {} for k in out}:
                path = _path(data_dir, symbol)
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps({"symbol": symbol, **out}, ensure_ascii=False), encoding="utf-8")
                os.replace(tmp, path)
        except Exception as exc:  # noqa: BLE001 - one ticker never stops the others
            errors[symbol] = type(exc).__name__
    return {"found": found, "kept": total_kept, "missing": {s: sorted(set(p)) for s, p in missing.items()}, "errors": errors}
