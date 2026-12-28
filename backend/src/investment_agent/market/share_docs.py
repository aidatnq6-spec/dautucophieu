"""Nhận số cổ phiếu khi có văn bản xác nhận (owner, 25/12/2026; docs/superpowers/specs/2026-12-25-so-co-phieu-co-van-ban-design.md).

HOSE and VNDirect each lag at times. When they disagree on a watched ticker's shares outstanding, the 20:00 run reads, on this machine (OCR,
never a model), the ticker's newest issue-result report or voting-share notice on HOSE and takes the source's count that document gives, to
the share: as the count after the issue, as the after column of a change table that adds up, or as the count before plus the shares
distributed. A document older than the ticker's latest ex-date does not know that issue and confirms nothing. A count the document only calls outstanding is not enough: reports print the count before the issue that
way too, and a lagging source would match it. Texts live in data/share-docs/<HOSE news id>.json, each document read once.
"""

import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable
from urllib.parse import quote

from .fundamentals import FundamentalsStore, confirmed_by_document, confirmed_by_issue, sources_disagree
from .insider_docs import MAX_BYTES, MAX_FILES, MEDIA, PAUSE, STATIC, _plain, news_id
from .leading import with_retries

NEWS_URL = ("https://api-finfo.vndirect.com.vn/v4/news?q=tagCodes:{ma}~newsType:issue,os~newsDate:gte:{since}"
            "&size=50&page=1&sort=newsDate:desc")
DIR, DAYS, MAX_PAGES = "share-docs", 120, 4
_ID = re.compile(r"^\d{1,12}$")
_RESULT = re.compile(r"kết quả.*(?:chào bán|phát hành|mua lại|cổ phiếu quỹ)", re.I)
_VOTING = re.compile(r"thay đổi số lượng cổ phiếu có quyền biểu quyết", re.I)
# The SSC's letters and the board's resolutions name the report without being it
_NOT = re.compile(r"công văn|văn bản|UBCKNN|nghị quyết", re.I)
_SHARES, _BONDS = re.compile(r"cổ phiếu|cổ phần|\bCP\b|\bESOP\b", re.I), re.compile(r"trái phiếu", re.I)

_N = r"(\d{1,3}(?:[.,]\d{3})+)"
_AFTER = re.compile(r"luu hanh(?:(?!truoc)[^:]){0,60}?\bsau\b(?:(?!truoc)[^:]){0,60}:\s*" + _N)
_TOTAL_AFTER = re.compile(r"tong so co phieu sau dot[^:]{0,100}:\s*" + _N + r"\D{0,80}?so luong co phieu dang luu hanh\s*:\s*" + _N)
_DISTRIBUTED = re.compile(r"\bso (?:luong )?co phieu da phan phoi[^:\d]{0,40}:\s*" + _N)
_ROW = re.compile(_N + r"[ |/]+" + _N + r"[ |/]+" + _N)
_TABLE = re.compile(r"truoc khi thay.*sau khi thay", re.S)


def _int(text: str) -> int:
    return int(re.sub(r"[.,]", "", text))


def candidates(ma: str, rows: list[dict]) -> list[dict]:
    """The result reports and voting-share notices of the ticker on the newest day that has one."""
    out = []
    for r in rows:
        title = " ".join(str(r.get("newsTitle") or "").split())
        if ma not in [t.strip() for t in str(r.get("tagCodes") or "").split(",")] or _NOT.search(title):
            continue
        if _BONDS.search(title) and not _SHARES.search(title):
            continue
        if _RESULT.search(title) or _VOTING.search(title):
            out.append({"id": news_id(r.get("newsUrl")), "ngay": str(r.get("newsDate") or "")[:10], "tieu_de": title, "url": r.get("newsUrl")})
    newest = max((c["ngay"] for c in out), default=None)
    return [c for c in out if c["ngay"] == newest]


def read_figures(text: str) -> dict:
    """sau: the counts stated as outstanding after the issue; bang: the after figure of the change table's last row that adds up (the
    voting shares come after the charter capital and the total); phan_phoi: the shares distributed."""
    text = _plain(text)
    after = {_int(m.group(1)) for m in _AFTER.finditer(text)} | {_int(m.group(2)) for m in _TOTAL_AFTER.finditer(text)}
    table = None
    if _TABLE.search(text):
        for m in _ROW.finditer(text):
            before, change, end = (_int(g) for g in m.groups())
            if end in (before + change, before - change):
                table = end
    given = _DISTRIBUTED.search(text)
    return {"sau": sorted(after), "bang": table, "phan_phoi": _int(given.group(1)) if given else None}


def confirm(held: str, want: str, docs: list[dict], *, other: str | None = None) -> dict | None:
    """The document that gives the count `want`, with how; None when none does or the documents give different counts after the issue.
    other: the count of the source that differs, which the shares distributed may be added to as to the held one."""
    goal, figures = int(want), [(d, read_figures(d["text"])) for d in docs]
    after = {n for _, f in figures for n in (*f["sau"], *([f["bang"]] if f["bang"] else []))}
    if after - {goal}:
        return None
    for d, f in figures:
        if goal in f["sau"]:
            return {**d, "cach": "ghi_dung_so"}
        if f["bang"] == goal:
            return {**d, "cach": "bang_thay_doi"}
    given = [(d, f["phan_phoi"]) for d, f in figures if f["phan_phoi"]]
    if given and goal - sum(n for _, n in given) in {int(b) for b in (held, other) if b}:
        return {**given[0][0], "cach": "cong_so_phan_phoi"}
    return None


def notice_pages(nid: str, *, get_json: Callable[[str], dict], get_bytes: Callable[[str], bytes], pdf_text: Callable[[bytes], list[str]],
                 sleep: Callable[[float], None]) -> list[str]:
    """The text of the notice's PDFs; a failing call raises, so nothing is stored and the notice is tried again on the next run."""
    files = [f for f in (get_json(MEDIA.format(id=nid)).get("data") or {}).get("list") or []
             if str(f.get("fileType") or "").lower() == ".pdf" and str(f.get("filePath") or "").startswith("~/")]
    pages: list[str] = []
    for f in files[:MAX_FILES]:
        sleep(PAUSE)
        data = get_bytes(STATIC + quote(f["filePath"][2:]))
        if len(data) <= MAX_BYTES:
            pages += pdf_text(data)
    return pages


def _text(data_dir: Path, item: dict, read_text, now: datetime) -> str:
    if not item["id"] or not _ID.fullmatch(item["id"]):
        return ""  # an older notice without a HOSE page to read
    path = Path(data_dir) / DIR / f"{item['id']}.json"
    if path.is_file():
        return "\n".join(json.loads(path.read_text(encoding="utf-8"))["pages"])
    pages = read_text(item["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({**item, "read_at": now.isoformat(), "pages": pages}, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return "\n".join(pages)


def sync_share_docs(data_dir: Path, symbols: list[str], *, get_text, read_text, now: datetime, sleep) -> dict:
    """Settle each watched ticker's disputed count from its newest document; counts only, one ticker failing never stops the others."""
    store = FundamentalsStore(Path(data_dir) / "fundamentals")
    get_text = with_retries(get_text, sleep)
    since = (now - timedelta(days=DAYS)).date().isoformat()
    checked, confirmed, by_issue, kept, errors = 0, 0, 0, 0, {}
    for ma in symbols:
        record = store.read(ma)
        check = (record or {}).get("shares_check") or {}
        if not sources_disagree(check) or confirmed_by_document(record):
            continue
        checked += 1
        try:
            items = candidates(ma, json.loads(get_text(NEWS_URL.format(ma=ma, since=since))).get("data") or [])
            ex = max((i["date"] for i in record.get("share_issues") or [] if i["date"] <= now.date().isoformat()), default="")
            docs = [{**i, "text": _text(data_dir, i, read_text, now)} for i in items if i["ngay"] >= ex]
            hose, vndirect = check["hose"], check["vndirect"]
            found = next(((f, want, other, name) for want, other, name in ((hose, vndirect, "HOSE"), (vndirect, hose, "VNDirect"))
                          if (f := confirm(record["shares_outstanding"], want, docs, other=other))), None)
            if found is None:
                if confirmed_by_issue(record):  # already VNDirect's, by the ratio of a free issue; a document is still awaited
                    by_issue += 1
                else:
                    kept += 1
                continue
            doc, count, other, name = found
            record["shares_outstanding"] = count
            record["shares_check"] = {**check, "decision": "document"}
            record["shares_document"] = {"shares": count, "nguon": name, "other": other, **{k: doc[k] for k in ("id", "ngay", "tieu_de", "url", "cach")}}
            record.pop("shares_issue", None)
            record.pop("shares_conflict_since", None)
            store.save(record)
            confirmed += 1
        except Exception as exc:  # noqa: BLE001 - the held count stays and the next run tries again
            errors[ma] = f"error:{type(exc).__name__}"
    return {"checked": checked, "confirmed": confirmed, "by_issue": by_issue, "kept": kept, "errors": errors}
