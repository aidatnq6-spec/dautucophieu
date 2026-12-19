"""Đổi lãnh đạo (owner, 15/12/2026; CGBA buổi 3 mục 2.2; docs/superpowers/specs/2026-12-15-doi-lanh-dao-design.md).

The 20:00 run (holders-sync) lists each watched ticker's VNDirect personnel news since 1 January two years back (the source keeps them from
2024) and keeps in data/personnel-news/<MÃ>.json those whose title names a new or departing board chair or CEO: date, title, link. A deputy,
a reappointment or a new term of the same person is left out. Titles only: whether the profit moved around the change is read from the
stored statements (valuation/quality.py). Public data; no AI.
"""

import json
import re
from pathlib import Path

from .leading import with_retries

NEWS_URL = ("https://api-finfo.vndirect.com.vn/v4/news?q=tagCodes:{ma}~newsType:personnel~newsDate:gte:{since}"
            "&size=100&page={page}&sort=newsDate:desc")
DIR, SOURCE = "personnel-news", "vndirect:news"
YEARS, MAX_PAGES, PAGE_SIZE = 3, 5, 100
_SYMBOL = re.compile(r"^[A-Z0-9]{3,10}$")
_DEPUTY = re.compile(r"phó\s+(?:tổng giám đốc|chủ tịch)", re.I)
_TOP = re.compile(r"chủ tịch (?:hđqt|hội đồng quản trị)|tổng giám đốc|giám đốc điều hành", re.I)
_CHANGE = re.compile(r"miễn nhiệm|từ nhiệm|thôi (?:giữ|đảm nhiệm|làm)|đơn từ|(?<!tái )bổ nhiệm(?! lại)|\bbầu\b", re.I)
_AGAIN = re.compile(r"tái bổ nhiệm|bổ nhiệm lại|tái cử|nhiệm kỳ", re.I)


def leadership_items(ma: str, rows: list[dict]) -> list[dict]:
    """The ticker's news, in the order given, whose title names a new or departing chair or CEO (a deputy's title is read without the
    deputy's role, so "Phó Tổng Giám đốc" alone is not kept)."""
    out = []
    for r in rows:
        title = " ".join(str(r.get("newsTitle") or "").split())
        tags = [t.strip() for t in str(r.get("tagCodes") or "").split(",")]
        bare = _DEPUTY.sub(" ", title)
        if ma not in tags or not _TOP.search(bare) or not _CHANGE.search(bare) or _AGAIN.search(bare):
            continue
        out.append({"id": str(r.get("newsId")), "ngay": str(r.get("newsDate") or ""), "tieu_de": title, "url": r.get("newsUrl") or r.get("dstockUrl")})
    return out


def _path(data_dir: Path, ma: str) -> Path | None:
    return Path(data_dir) / DIR / f"{ma}.json" if _SYMBOL.fullmatch(ma or "") else None


def stored_personnel_news(data_dir: Path, ma: str) -> dict | None:
    path = _path(data_dir, ma)
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path and path.is_file() else None
    except (OSError, ValueError):
        return None


def sync_personnel_news(data_dir: Path, symbols: list[str], *, get_text, now, sleep=None) -> dict:
    """Every watched ticker's changes of chair or CEO since 1 January of the year two years back, paging until a short page; a ticker
    failing keeps what was stored."""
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
        items = leadership_items(ma, rows)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps({"ma": ma, "nguon": SOURCE, "lay_luc": now.isoformat(), "tu_ngay": since, "tin": items}, ensure_ascii=False),
                       encoding="utf-8")
        tmp.replace(path)
        done += 1
        with_news += bool(items)
    return {"tickers": done, "with_news": with_news, "errors": errors}
