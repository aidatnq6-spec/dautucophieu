"""Gợi ý đợt ESOP từ tin công bố (owner, 13/12/2026; docs/superpowers/specs/2026-12-13-goi-y-esop-design.md).

The 20:00 run lists each watched ticker's VNDirect disclosure news of the three latest years (issues, issue results, charters,
resolutions, dividends, listings) and keeps those whose title names an ESOP issue in data/esop-news/<MÃ>.json: date, title, links, and the kind (board
resolution, notice, result report). A year with a result report but no issue in the owner's Sổ ESOP is a hint to enter it. Titles only:
no figure is taken from the news. Public data; no AI.
"""

import json
import re
from pathlib import Path

from .leading import with_retries

NEWS_URL = ("https://api-finfo.vndirect.com.vn/v4/news?q=tagCodes:{ma}~newsType:issue,os,charter,resolutions,dividend,listed~newsDate:gte:{since}"
            "&size=100&page={page}&sort=newsDate:desc")
DIR, SOURCE = "esop-news", "vndirect:news"
YEARS, MAX_PAGES, PAGE_SIZE = 3, 10, 100
_SYMBOL = re.compile(r"^[A-Z0-9]{3,10}$")
_ESOP = re.compile(r"\bESOP\b|người lao động|cán bộ nhân viên|\bCBNV\b", re.I)
# The SSC's letter acknowledging a report names the report ("công văn ... tài liệu báo cáo kết quả") but is not one (owner, 14/12/2026)
_LETTER = re.compile(r"công văn|đã nhận được tài liệu", re.I)
_KINDS = (("ket_qua", re.compile(r"kết quả (?:đợt )?(?:phát hành|chào bán)", re.I)), ("thong_bao", re.compile(r"thông báo (?:về việc )?phát hành", re.I)),
          ("nghi_quyet", re.compile(r"nghị quyết", re.I)))


def esop_items(ma: str, rows: list[dict]) -> list[dict]:
    """The news of the ticker whose title names an ESOP issue, in the order given, each with its kind."""
    out = []
    for r in rows:
        title = " ".join(str(r.get("newsTitle") or "").split())
        tags = [t.strip() for t in str(r.get("tagCodes") or "").split(",")]
        if ma not in tags or not _ESOP.search(title):
            continue
        kind = "khac" if _LETTER.search(title) else next((k for k, p in _KINDS if p.search(title)), "khac")
        files = [a.get("url") for a in r.get("attachments") or [] if a.get("url")]
        out.append({"id": str(r.get("newsId")), "ngay": str(r.get("newsDate") or ""), "tieu_de": title, "kind": kind,
                    "url": r.get("newsUrl") or r.get("dstockUrl"), "tep": files[0] if files else None})
    return out


def esop_hints(items: list[dict], entries: list[dict]) -> list[dict]:
    """Years, newest first, with no issue in the book (an issue covers the year it is booked in and the year of its date): loai
    "ket_qua" for a year with a result report, with the ids of those reports; loai "chua_ket_qua" (owner, 14/12/2026) for a year with a
    board resolution or issue notice but no result report that year or the next (a December resolution may report in January), with
    the ids of those news. A result report's title may not name ESOP (KDH 2026), so the second kind still asks to enter the year."""
    covered = {e.get("year") for e in entries} | {str(e.get("date") or "")[:4] for e in entries}
    results: dict[str, list[str]] = {}
    plans: dict[str, list[str]] = {}
    for i in items:
        year = i["ngay"][:4]
        if i["kind"] == "ket_qua":
            results.setdefault(year, []).append(i["id"])
        elif i["kind"] in ("nghi_quyet", "thong_bao"):
            plans.setdefault(year, []).append(i["id"])
    hints = {y: {"nam": y, "tin": ids, "loai": "ket_qua"} for y, ids in results.items() if y not in covered}
    for y, ids in plans.items():
        if y not in covered and y not in results and str(int(y) + 1) not in results:
            hints[y] = {"nam": y, "tin": sorted(ids, key=lambda i: next(n["ngay"] for n in items if n["id"] == i)), "loai": "chua_ket_qua"}
    return [hints[y] for y in sorted(hints, reverse=True)]


def _path(data_dir: Path, ma: str) -> Path | None:
    return Path(data_dir) / DIR / f"{ma}.json" if _SYMBOL.fullmatch(ma or "") else None


def stored_esop_news(data_dir: Path, ma: str) -> dict | None:
    path = _path(data_dir, ma)
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path and path.is_file() else None
    except (OSError, ValueError):
        return None


def sync_esop_news(data_dir: Path, symbols: list[str], *, get_text, now, sleep=None) -> dict:
    """Every watched ticker's ESOP news since 1 January of the year two years back, paging until a short page; a ticker failing keeps
    what was stored."""
    import time
    sleep = sleep or time.sleep
    get_text = with_retries(get_text, sleep)
    since = f"{now.year - YEARS + 1}-01-01"
    done, with_news, errors = 0, 0, {}
    for ma in symbols:
        path = _path(data_dir, ma)
        if path is None:
            continue
        rows = []
        try:
            for page in range(1, MAX_PAGES + 1):
                got = json.loads(get_text(NEWS_URL.format(ma=ma, since=since, page=page))).get("data") or []
                rows += got
                sleep(0.5)
                if len(got) < PAGE_SIZE:
                    break
        except Exception as exc:  # noqa: BLE001 - one ticker failing never stops the others
            errors[ma] = f"error:{type(exc).__name__}"
            continue
        items = esop_items(ma, rows)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps({"ma": ma, "nguon": SOURCE, "lay_luc": now.isoformat(), "tu_ngay": since, "tin": items}, ensure_ascii=False),
                       encoding="utf-8")
        tmp.replace(path)
        done += 1
        with_news += bool(items)
    return {"tickers": done, "with_news": with_news, "errors": errors}
