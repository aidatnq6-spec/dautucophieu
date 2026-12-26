"""Đổi phạm vi hợp nhất (owner, 26/12/2026; docs/superpowers/specs/2026-12-26-doi-pham-vi-hop-nhat-design.md): the sentence in which a
stored consolidated statement (data/filings) says that a company is consolidated another way, left the group or joined it, on a day that
leaves the statement's quarter and the same quarter a year before on different scopes. Quoted as read, OCR mistakes included; the
accounting-policy sentences every statement carries ("kể từ ngày mất quyền kiểm soát") are not matched. Nothing is estimated."""

import re
from datetime import date, timedelta
from pathlib import Path

from .filings import FilingStore, is_parent_only, plain, scanned

# "phuong phep" is OCR's; "trực tiếp" is left out: a subsidiary moved inside the group stays consolidated
_GROUP = r"(?:tap\s+doan|tong\s+cong\s+ty|cong\s+ty(?!\s+(?:con|lien))|ngan\s+hang|nhom\s+cong\s+ty)"
KINDS = {
    "phuong_phap": re.compile(r"thay\s+doi\s+(?:phuong\s+ph.p|pham\s+vi)\s+hop\s+nhat"),
    "ra": re.compile(r"khong\s+con\s+la\s+(?:mot\s+)?cong\s+ty\s+con(?!\s+truc\s+tiep)|tro\s+thanh\s+cong\s+ty\s+lien\s+ket\s+cua\s+" + _GROUP),
    "vao": re.compile(r"tro\s+thanh\s+(?:mot\s+)?cong\s+ty\s+con(?=\s*\)|\s+cua\s+\W{0,3}" + _GROUP + ")"),
}
_FELL = re.compile(r"giam\s+(?:ty\s+le|tu)")  # an associate that was a subsidiary: its holding fell; a new associate is no change of scope
_DAY = re.compile(r"(\d{1,2})\W{0,4}(?:/|thang)\W{0,3}(\d{1,2})\W{0,4}(?:/|nam)\W{0,3}(\d{4})(?!\d)")
_FROM = re.compile(r"\W{0,3}(?:\w+\W+){0,8}?tu\s+(?:ngay\s+)?(?=\d)")
_SAME_BASIS = re.compile(r"theo\s+cung\s+mot\s+phuong\s+ph.p\s+ke\s+toan")
_END = re.compile(r"[.;](?=\s)|\n\s*\n")
BEFORE, AFTER = 420, 320
FILED_AFTER = timedelta(days=16)  # no statement is out sooner after its quarter closed


def _compared_from(filed: str) -> date:
    """The first day of the quarter a year before the last one closed when the statement was filed."""
    d = date.fromisoformat(filed) - FILED_AFTER
    q = (d.month - 1) // 3  # quarters closed in d's year
    y, q = (d.year, q) if q else (d.year - 1, 4)
    return date(y - 1, q * 3 - 2, 1)


def _consolidated(title: str) -> bool:
    return not is_parent_only(title) and ("hop nhat" in plain(title) or not re.search(r"\bme\b", plain(title)))  # "BCTC ME Quy 3.2026"


def _real(m: re.Match) -> date | None:
    try:
        return date(int(m[3]), int(m[2]), int(m[1]))
    except ValueError:
        return None


def _quote(text: str, flat: str, start: int, end: int) -> tuple[int, int]:
    """The sentence of the match, with the one before it when it opens with "Theo đó" or "Sau khi" (the day stands there)."""
    low = max(0, start - BEFORE)
    ends = [low]
    for m in _END.finditer(flat[low:start]):
        if not flat[ends[-1]:low + m.end()].strip():  # a blank line right after a full stop is the same end
            ends[-1] = low + m.end()
        else:
            ends.append(low + m.end())
    a = ends[-1]
    if len(ends) > 1 and re.match(r"\W*(?:theo\s+do|sau\s+khi)", flat[a:start]):
        a = ends[-2]
    opening = [m.start() for m in re.finditer(r"\btu\s*ngay\s+\d", flat[a:start]) if text[a + m.start()] == "T"]
    if opening:  # figures of a table run into the sentence: begin at its capital "Từ ngày"
        a += opening[-1]
    stop = _END.search(flat, end)
    return a, min(stop.end() if stop else len(text), end + AFTER)


def _day_of(flat: str, a: int, start: int, end: int) -> tuple[date | None, str | None]:
    lead = _FROM.match(flat, end)
    found = _DAY.match(flat, lead.end()) if lead else None
    found = found or next(iter(reversed(list(_DAY.finditer(flat, a, start)))), None)
    return (_real(found), re.sub(r"\s+", " ", found[0])) if found else (None, None)


def scope_changes(records: list[dict]) -> dict:
    """records: FilingStore.records of the ticker, newest first. doc: the newest consolidated statement; read: how many were read; changes:
    for each kind, the first sentence of the newest statement that has one, its page, the day read (None when OCR gave an impossible or
    future one) and the other pages that say so; same_basis: the page where that statement gives last year on the new scope."""
    docs = [r for r in records if r.get("loai") == "bctc" and r.get("ngay") and _consolidated(r.get("tieu_de") or "")]
    head = lambda r: {"tieu_de": r.get("tieu_de"), "ngay": r["ngay"], "nguon": r.get("nguon"), "ocr": scanned(r) != "không"}
    out = {"doc": head(docs[0]) if docs else None, "read": len(docs), "changes": []}
    if not docs:
        return out
    since = _compared_from(docs[0]["ngay"])
    found: dict[str, dict] = {}
    for r in docs:
        if len(found) == len(KINDS):
            break
        pages = [plain(t) for t in r.get("trang") or []]
        filed, here = date.fromisoformat(r["ngay"]), {}
        for i, flat in enumerate(pages):
            for kind, pattern in KINDS.items():
                if kind in found:
                    continue
                for m in pattern.finditer(flat):
                    a, b = _quote(r["trang"][i], flat, m.start(), m.end())
                    if "lien" in m[0] and not _FELL.search(flat, a if a < m.start() - 200 else max(0, m.start() - 200), m.start()):
                        continue
                    day, written = _day_of(flat, a, m.start(), m.end())
                    if written is None or (day and day <= since):
                        continue
                    if kind in here:
                        if i + 1 != here[kind]["trang"] and i + 1 not in here[kind]["trang_khac"]:
                            here[kind]["trang_khac"].append(i + 1)
                        continue
                    here[kind] = {"loai": kind, "cau": re.sub(r"\s+", " ", r["trang"][i][a:b]).strip(" |~_—-\"“”"), "trang": i + 1,
                                  "ngay": day.isoformat() if day and day <= filed else None, "trang_khac": [], "van_ban": head(r)}
        if here:
            same = next((i + 1 for i, flat in enumerate(pages) if _SAME_BASIS.search(flat)), None)
            for c in here.values():
                c["cung_phuong_phap"] = same if c["loai"] == "phuong_phap" else None
            found.update(here)
    out["changes"] = [found[k] for k in KINDS if k in found]
    return out


_CACHE: dict[tuple[str, str], tuple[tuple, dict]] = {}


def stored_scope_changes(data_dir: Path, symbol: str) -> dict:
    """scope_changes of the ticker's stored filings, read again only when the folder changed (as stored_legal_matters)."""
    root = Path(data_dir) / "filings"
    folder = root / symbol
    try:
        key = (folder.stat().st_mtime_ns, sum(1 for _ in folder.iterdir()))
    except OSError:
        return {"doc": None, "read": 0, "changes": []}
    cached = _CACHE.get((str(root), symbol))
    if cached and cached[0] == key:
        return cached[1]
    out = scope_changes(FilingStore(root).records(symbol))
    _CACHE[(str(root), symbol)] = (key, out)
    return out
