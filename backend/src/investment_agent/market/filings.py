"""Văn bản công bố (owner, 28/11/2026; docs/superpowers/specs/2026-11-28-van-ban-cong-bo-design.md).

The 20:00 run reads watched tickers' own filings (financial statements from the company's shareholder page, board resolutions from
that page and VNDirect's news) on this machine and keeps their text page by page in data/filings/<MÃ>/<id>.json; the public MCP tool
van_ban_cong_bo searches that text. Nothing here is summarised or interpreted: the pages are kept as read, OCR mistakes included.
"""

import hashlib
import html
import json
import re
import unicodedata
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

from .leading import with_retries

_SYMBOL = re.compile(r"^[A-Z0-9]{3,10}$")
_ID = re.compile(r"^[0-9a-f]{16}$")


def _fold(ch: str) -> str:
    """One character without accents, lower case, đ as d: one character in, one out, so positions stay put."""
    if ch in "đĐ":
        return "d"
    base = unicodedata.normalize("NFD", ch)[0].lower()
    return base[0] if base else ch


class _Folded(dict):
    """_fold remembered by character, for str.translate."""

    def __missing__(self, code: int) -> str:
        self[code] = out = _fold(chr(code))
        return out


_FOLDED = _Folded()


def plain(text: str) -> str:
    return text.translate(_FOLDED)


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found, self._href, self._text = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._text = dict(attrs).get("href"), []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.found.append((self._href, "".join(self._text)))
            self._href = None


def links_on_page(page_html: str, page_url: str) -> list[dict]:
    """Every link to a PDF on a page, as an absolute url with its label (tags dropped, spaces collapsed)."""
    parser = _Links()
    try:
        parser.feed(page_html)
    except Exception:  # noqa: BLE001 - html.parser gives up on garbage (a site serving binary as text): keep what came before it
        pass
    out, seen = [], set()
    for href, text in parser.found:
        url = urljoin(page_url, html.unescape(href.strip()))
        if not url.lower().split("?")[0].endswith(".pdf") or url in seen:
            continue
        seen.add(url)
        out.append({"url": url, "nhan": re.sub(r"\s+", " ", text).strip()})
    return out


_STATEMENTS = ("bctc", "bao cao tai chinh")
_PARENT_ONLY = ("cong ty me", "rieng")
_RESOLUTIONS = ("nghi quyet", "nq hdqt", "quyet dinh", "dhdcd")
_RESOLUTION_FIRST = ("nghi quyet", "nq ", "quyet dinh", "bien ban", "cbtt nq")


def is_parent_only(label: str) -> bool:
    """The parent company's own statement ("Công ty Mẹ", "riêng"), not a consolidated one ("hợp nhất Công ty mẹ và các công ty con")."""
    p = plain(label)
    return "hop nhat" not in p and any(k in p for k in _PARENT_ONLY)


def classify(label: str) -> str | None:
    """bctc for a financial statement, nghi_quyet for a resolution or decision (also one that approves a statement), None otherwise.
    A parent-only statement is still bctc: the sync drops it only when a consolidated one carries the same day."""
    p = plain(label).strip()
    if p.startswith(_RESOLUTION_FIRST):
        return "nghi_quyet"
    if any(k in p for k in _STATEMENTS):
        return "bctc"
    return "nghi_quyet" if any(k in p for k in _RESOLUTIONS) else None


def _day(y: int, m: int, d: int) -> str | None:
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return None


def label_date(label: str, url: str) -> str | None:
    """The day in the label's "(dd/mm/yyyy)", else the /YYYYMMDD- the url starts its file name with; None when neither is a real day."""
    found = re.search(r"\((\d{1,2})/(\d{1,2})/(\d{4})\)", label)
    if found:
        return _day(int(found.group(3)), int(found.group(2)), int(found.group(1)))
    found = re.search(r"/(\d{4})(\d{2})(\d{2})[-_]", url)
    return _day(int(found.group(1)), int(found.group(2)), int(found.group(3))) if found else None


def doc_id(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]


class FilingStore:
    """data/filings/<MÃ>/<id>.json, one file a document, and _state.json for files skipped or failing."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def _folder(self, ma: str) -> Path:
        if not _SYMBOL.fullmatch(ma or ""):
            raise ValueError("invalid symbol")
        return self.root / ma

    def read(self, ma: str, doc: str) -> dict | None:
        if not _ID.fullmatch(doc or ""):
            return None
        path = self._folder(ma) / f"{doc}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def save(self, record: dict) -> None:
        folder = self._folder(record["ma"])
        folder.mkdir(parents=True, exist_ok=True)
        tmp = folder / f"{record['id']}.json.tmp"
        tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        tmp.replace(folder / f"{record['id']}.json")

    def records(self, ma: str) -> list[dict]:
        """Every stored document of the ticker with its pages, newest first (undated last); a file that does not read is left out."""
        folder = self._folder(ma)
        out = []
        for path in folder.glob("*.json") if folder.is_dir() else []:
            try:
                out.append(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                continue
        return sorted(out, key=lambda r: (r.get("ngay") is not None, r.get("ngay") or "", r.get("lay_luc") or ""), reverse=True)

    def list(self, ma: str) -> list[dict]:
        return [{k: v for k, v in r.items() if k != "trang"} for r in self.records(ma)]

    def state(self) -> dict:
        path = self.root / "_state.json"
        try:
            return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except (OSError, ValueError):
            return {}

    def save_state(self, state: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "_state.json").write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")


SOURCES_FILE = "report-sources.json"
NEWS_KINDS = {"resolutions", "meeting", "other_rights", "management_reports"}
NEWS_SIZE, NEWS_PAGES = 100, 20  # by kind and to the last page (20/12/2026): the newest 100 of every kind left older decisions out
NEWS_URL = ("https://api-finfo.vndirect.com.vn/v4/news?q=tagCodes:{ma}~newsType:" + ",".join(sorted(NEWS_KINDS))
            + "~newsDate:gte:{since}&size=100&page={page}&sort=newsDate:desc")
MAX_BYTES, MAX_PAGES, MAX_ATTEMPTS = 30 * 1024 * 1024, 120, 3
SINCE = "2026-04-01"


USER_AGENT = "investment-agent/0.1 (personal use)"
ROBOTS_NO = "robots.txt không cho đọc"
REFUSED = {403: "nguồn không cho tải (403)", 404: "nguồn không còn tệp (404)"}  # an answer, not a failure (owner 20/12/2026)
REFUSED_DAYS = 30  # asked again after this long, never given up


def _file_key(url: str) -> str:
    """The file name folded to letters and digits with "sign" dropped, to match a company's file with VNDirect's copy of it
    (20260818-kdh-cbtt-nq-...-cong-ty-con-1.pdf, "20260818 - KDH - CBTT NQ ... Cong ty con sign.pdf")."""
    from urllib.parse import unquote
    name = plain(unquote(url.rsplit("/", 1)[-1].split("?")[0]))
    name = re.sub(r"\.pdf$", "", name)
    return "".join(w for w in re.sub(r"[^a-z0-9]+", " ", name).split() if w != "sign")


def _same_file(company_key: str, vndirect_key: str) -> bool:
    """VNDirect's copy of a company's file: the same name, or the company's with a copy number after it ("...-1")."""
    rest = company_key[len(vndirect_key):] if company_key.startswith(vndirect_key) else None
    return bool(vndirect_key) and rest is not None and re.fullmatch(r"\d{0,2}", rest) is not None


def _robots(url: str, get_text, cache: dict) -> bool:
    """Whether robots.txt of the url's site lets this app read it. No robots.txt (404, 410) allows all; any other failure to read it
    allows nothing tonight."""
    from urllib.parse import urlsplit
    from urllib.robotparser import RobotFileParser
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    if origin not in cache:
        parser = RobotFileParser()
        try:
            parser.parse(get_text(origin + "/robots.txt").splitlines())
        except Exception as exc:  # noqa: BLE001
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if status not in (404, 410):
                cache[origin] = None
                return False
            parser.parse([])
        cache[origin] = parser
    parser = cache[origin]
    return parser is not None and parser.can_fetch(USER_AGENT, url)


def _sources(data_dir: Path) -> dict:
    path = Path(data_dir) / SOURCES_FILE
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, ValueError):
        return {}


CAFEF_URL = "https://cafef.vn/du-lieu/Ajax/PageNew/FileBCTC.ashx?Symbol={ma}&Type=1&Year=0"


def _cafef_statements(ma: str, *, get_text, sleep, since: str, page_errors: dict, robots: dict) -> list[dict] | None:
    """CafeF's statements for one ticker, or None when CafeF has none or cannot be read (the company's page is used then). A
    parent-only statement is dropped when the same period has a consolidated one. The date is the YYYYMMDD after "<MÃ>_" in the file
    name (or before "_-_<MÃ>_"); a file without it is kept only when its year is the since year or later."""
    url = CAFEF_URL.format(ma=ma)
    if not _robots(url, get_text, robots):
        page_errors[f"{ma} cafef"] = ROBOTS_NO
        return None
    try:
        rows = json.loads(get_text(url)).get("Data") or []
    except Exception as exc:  # noqa: BLE001 - CafeF failing leaves the company's page
        page_errors[f"{ma} cafef"] = f"error:{type(exc).__name__}"
        return None
    finally:
        sleep(1)
    found = []
    for row in rows:
        link, name = str(row.get("Link") or "").split("?")[0], str(row.get("Name") or "").strip()
        if not link.lower().endswith(".pdf") or not name:
            continue
        name_part = link.rsplit("/", 1)[-1]
        m = (re.match(rf"{re.escape(ma)}_(\d{{4}})(\d{{2}})(\d{{2}})", name_part)
             or re.match(rf"(\d{{4}})(\d{{2}})(\d{{2}})_-_{re.escape(ma)}_", name_part))
        day = _day(int(m[1]), int(m[2]), int(m[3])) if m else None
        if day is None and int(row.get("Year") or 0) < int(since[:4]):
            continue
        found.append({"url": link, "nhan": name, "loai": "bctc", "ngay": day, "ky": str(row.get("Time") or ""), "trang_nguon": url,
                      "robots": _robots(link, get_text, robots)})
    if not found:
        return None
    consolidated = {f["ky"] for f in found if not is_parent_only(f["nhan"])}
    return [{k: v for k, v in f.items() if k != "ky"} for f in found if not (is_parent_only(f["nhan"]) and f["ky"] in consolidated)]


def _years(label: str, url: str) -> list[int]:
    """The years the label and the file name give."""
    from urllib.parse import unquote
    return [int(y) for y in re.findall(r"(?<!\d)20\d\d(?!\d)", f"{label} {unquote(url.rsplit('/', 1)[-1])}")]


def _candidates(ma: str, source: dict, *, get_text, sleep, since: str, page_errors: dict, robots: dict) -> list[dict]:
    """The PDFs to keep for one ticker: the company's pages first (they carry decisions VNDirect lacks), then VNDirect's news.
    Distinct urls stay distinct; a VNDirect attachment is dropped only when it is the company's own file; a parent-only statement is
    dropped when a consolidated one carries the same day."""
    company, vndirect = [], []
    cafef = _cafef_statements(ma, get_text=get_text, sleep=sleep, since=since, page_errors=page_errors, robots=robots)
    company += cafef or []
    for field in ("cbtt",) if cafef else ("bctc", "cbtt"):
        url = source.get(field)
        if not url:
            continue
        if not _robots(url, get_text, robots):
            page_errors[f"{ma} {field}"] = ROBOTS_NO
            continue
        try:
            page = get_text(url)
        except Exception as exc:  # noqa: BLE001 - one page failing leaves the other sources
            page_errors[f"{ma} {field}"] = f"error:{type(exc).__name__}"
            continue
        finally:
            sleep(1)
        for link in links_on_page(page, getattr(page, "url", url)):  # a redirected page's links resolve where it landed
            kind, day = classify(link["nhan"]), label_date(link["nhan"], link["url"])
            years = _years(link["nhan"], link["url"])
            if day is None and years and max(years) < int(since[:4]):
                continue  # no day, and its name gives only years before the window (owner, 20/12/2026)
            if kind:
                company.append({"url": link["url"], "nhan": link["nhan"], "loai": kind, "ngay": day,
                                "trang_nguon": url, "robots": _robots(link["url"], get_text, robots)})
    rows = []
    for page in range(1, NEWS_PAGES + 1):
        try:
            got = json.loads(get_text(NEWS_URL.format(ma=ma, since=since, page=page))).get("data") or []
        except Exception as exc:  # noqa: BLE001 - the pages read before it stay
            page_errors[f"{ma} vndirect"] = f"error:{type(exc).__name__}"
            break
        finally:
            sleep(1)
        rows += got
        if len(got) < NEWS_SIZE:
            break
    for row in rows:
        if row.get("newsType") not in NEWS_KINDS:
            continue
        for att in row.get("attachments") or []:
            url = str(att.get("url") or "")
            if url.lower().split("?")[0].endswith(".pdf"):
                vndirect.append({"url": url, "nhan": str(row.get("newsTitle") or "").strip(), "loai": "nghi_quyet",
                                 "ngay": str(row.get("newsDate") or "")[:10] or None, "trang_nguon": row.get("dstockUrl"), "robots": True})
    consolidated_days = {c["ngay"] for c in company if c["loai"] == "bctc" and not is_parent_only(c["nhan"])}
    company = [c for c in company if not (c["loai"] == "bctc" and is_parent_only(c["nhan"]) and c["ngay"] in consolidated_days)]
    company_keys = [_file_key(c["url"]) for c in company]
    vndirect = [v for v in vndirect if not any(_same_file(k, _file_key(v["url"])) for k in company_keys)]
    kept, urls = [], set()
    for c in company + vndirect:
        if (c["ngay"] is not None and c["ngay"] < since) or c["url"] in urls:
            continue
        urls.add(c["url"])
        kept.append({**c, "ma": ma, "id": doc_id(c["url"])})
    return kept


GROUPS = ("bctc", "bao_cao_quan_tri", "nghi_quyet", "khong_ro_ngay")  # the owner's reading order, 20/12/2026
PAPERWORK = "thu_tuc_hop"  # agendas, invitations, ballots, record dates: not read (owner, 20/12/2026)
_PAPERWORK = re.compile(r"tai lieu|du thao|thu moi|thong bao (moi )?hop|phieu bieu quyet|uy quyen|dkcc|ngay dang ky cuoi|ke hoach to chuc"
                        r"|huy ngay|chot ds")


def _group(c: dict) -> str:
    """Told from the title: a governance report, meeting paperwork (a title naming a resolution never is), else a decision."""
    if c["ngay"] is None and not _years(c["nhan"], c["url"]):
        return "khong_ro_ngay"
    if c["loai"] == "bctc":
        return "bctc"
    title = plain(c["nhan"])
    if "nghi quyet" in title:
        return "nghi_quyet"
    if re.search(r"bao cao (tinh hinh )?quan tri", title):
        return "bao_cao_quan_tri"
    return PAPERWORK if _PAPERWORK.search(title) else "nghi_quyet"


def _priority(c: dict) -> tuple:
    return (c["ngay"] is not None, c["ngay"] or "")


def _in_turns(todo: list[dict], held=frozenset()) -> list[dict]:
    """Group after group (GROUPS); inside a group each ticker takes a turn (owner, 14/12/2026): round n holds every ticker's n-th file,
    the newest first, so no ticker's backlog holds the night. Within a round the tickers held come first (owner, 27/12/2026)."""
    out = []
    for group in GROUPS:
        queues: dict[str, list[dict]] = {}
        for c in todo:
            if _group(c) == group:
                queues.setdefault(c["ma"], []).append(c)
        for q in queues.values():
            q.sort(key=_priority, reverse=True)
        for n in range(max((len(q) for q in queues.values()), default=0)):
            out += sorted((q[n] for q in queues.values() if n < len(q)), key=lambda c: (c["ma"] in held, *_priority(c)), reverse=True)
    return out


def _refused_lately(seen: dict, now) -> bool:
    from datetime import date
    return bool(seen.get("refused_at")) and (now.date() - date.fromisoformat(seen["refused_at"])).days < REFUSED_DAYS


def sync_filings(data_dir: Path, symbols: list[str], *, get_text, get_bytes, read_pdf, now, clock=None, sleep=None,
                 max_files: int = 60, budget_seconds: float = 1500, file_seconds: float = 600, since: str = SINCE, held=frozenset()) -> dict:
    """Read up to max_files new filings of the given tickers within the time budget (counted from the start, source pages included):
    group after group (GROUPS), each ticker in turn inside a group; a file starts only when file_seconds of the budget are left. read_pdf(bytes) ->
    (page texts, pages read by OCR[, page numbers OCR could not read[, how sure OCR is by 0-based page, as with_ocr says]]). A file over 30 MB or 120 pages is skipped for good; each start
    counts as an attempt before the download, so a file whose step is killed is not retried for ever; three attempts and it is left.
    A 403 or 404 is the source's answer: kept with its reason (refused), no error and no attempt, asked again after REFUSED_DAYS.
    What the budget leaves stays pending, counted by group in pending_groups. Meeting paperwork is never read, only counted (paperwork)."""
    import time
    clock, sleep = clock or time.monotonic, sleep or time.sleep
    get_text, get_bytes = with_retries(get_text, sleep), with_retries(get_bytes, sleep)
    start = clock()
    store = FilingStore(Path(data_dir) / "filings")
    state, sources, page_errors, robots = store.state(), _sources(data_dir), {}, {}
    todo, skipped, refused, paperwork = [], {}, {}, 0
    for ma in symbols:
        if not _SYMBOL.fullmatch(ma or ""):
            continue
        for c in _candidates(ma, sources.get(ma) or {}, get_text=get_text, sleep=sleep, since=since, page_errors=page_errors,
                             robots=robots):
            seen = state.get(c["id"]) or {}
            if seen.get("skipped") or seen.get("attempts", 0) >= MAX_ATTEMPTS or store.read(ma, c["id"]) is not None:
                continue
            if _group(c) == PAPERWORK:
                paperwork += 1
                continue
            if _refused_lately(seen, now):
                continue
            if not c["robots"]:
                skipped[c["id"]] = ROBOTS_NO
                continue
            todo.append(c)
    todo = _in_turns(todo, held)
    read, errors, tried = [], {}, 0
    for c in todo:
        if tried >= max_files or budget_seconds - (clock() - start) < file_seconds:
            break
        tried += 1
        entry = state.setdefault(c["id"], {"ma": c["ma"], "nguon": c["url"]})
        entry["attempts"] = entry.get("attempts", 0) + 1
        store.save_state(state)
        try:
            data = get_bytes(c["url"])
            if len(data) > MAX_BYTES:
                entry["skipped"] = skipped[c["id"]] = "tệp quá 30 MB"
                store.save_state(state)
                continue
            result = read_pdf(data)
            pages, ocr_pages = result[0], result[1]
            unread = sorted(result[2]) if len(result) > 2 else []
            if len(pages) > MAX_PAGES:
                entry["skipped"] = skipped[c["id"]] = "quá 120 trang"
                store.save_state(state)
                continue
        except Exception as exc:  # noqa: BLE001 - one file failing never stops the others
            why = REFUSED.get(getattr(getattr(exc, "response", None), "status_code", None))
            if why:
                entry["refused"] = refused[c["id"]] = why
                entry["refused_at"] = now.date().isoformat()
                entry.pop("attempts")
                store.save_state(state)
                continue
            errors[c["id"]] = f"error:{type(exc).__name__}"
            continue
        store.save({"ma": c["ma"], "id": c["id"], "loai": c["loai"], "tieu_de": c["nhan"], "ngay": c["ngay"], "nguon": c["url"],
                    "trang_nguon": c["trang_nguon"], "lay_luc": now.isoformat(), "so_trang": len(pages), "ocr": ocr_pages,
                    "trang_chua_doc": unread, **_clear(result[3] if len(result) > 3 else {}),
                    "trang": [unicodedata.normalize("NFC", p) for p in pages]})
        state.pop(c["id"], None)
        store.save_state(state)
        read.append(c["id"])
    out = {"read": read, "skipped": skipped, "refused": refused, "errors": errors, "pending": len(todo) - tried, "paperwork": paperwork,
           "pending_groups": dict(Counter(_group(c) for c in todo[tried:]))}
    return {**out, **({"page_errors": page_errors} if page_errors else {})}


def _clear(sure: dict[int, float], before: list[int] | None = None) -> dict:
    """trang_ro: the pages, 1-based, with hardly a common word that OCR is nevertheless sure of (lists of names and addresses)."""
    from ..insights.ocr import SURE
    pages = sorted({*(before or []), *(i + 1 for i, value in sure.items() if value >= SURE)})
    return {"trang_ro": pages} if pages else {}


def hard_pages(record: dict) -> list[int]:
    """The pages, 1-based, with hardly a common word that OCR is not sure of: noise, or names and figures it may have misread."""
    from ..insights.ocr import is_garbled
    clear = set(record.get("trang_ro") or [])
    return [i for i, page in enumerate(record.get("trang") or [], 1) if i not in clear and is_garbled(page)]


REREAD_WAY = 3  # 1 (no mark): Vietnamese pages only; 2 (20/12/2026): English ones as well; 3 (20/12/2026): how sure OCR is, for names


def reread_garbled(data_dir: Path, *, get_bytes, read_pages, now, sleep=None, max_files: int = 200) -> dict:
    """Đọc lại trang nằm ngang (20/12/2026): stored files whose pages came out as noise are downloaded again and those pages only are read
    again; read_pages(bytes, pages, 0-based wanted) -> the texts of every page, or those and how sure OCR is (as with_ocr says). The rest of the record stays. A file read again is marked
    (doc_lai, with the way it was read) and not tried a second time that way; one that fails keeps its text and is tried the next time the command runs."""
    import time

    from ..insights.ocr import UPRIGHT, is_garbled
    sleep = sleep or time.sleep
    store, todo = FilingStore(Path(data_dir) / "filings"), []
    for folder in sorted(p for p in store.root.glob("*") if p.is_dir() and _SYMBOL.fullmatch(p.name)):
        for r in store.records(folder.name):
            wanted = frozenset(i - 1 for i in hard_pages(r))
            if wanted and r.get("doc_lai", {}).get("cach", 1 if "doc_lai" in r else 0) < REREAD_WAY:
                todo.append((r["ma"], r["id"], wanted))
    files = pages_read = fixed = 0
    errors = {}
    for ma, doc, wanted in todo[:max_files]:
        record = store.read(ma, doc)
        try:
            result = read_pages(get_bytes(record["nguon"]), record["trang"], wanted)
            texts, sure = result if isinstance(result, tuple) else (result, {})
            if len(texts) != len(record["trang"]):
                raise ValueError("the file no longer has the pages stored")
        except Exception as exc:  # noqa: BLE001 - one file failing never stops the others
            errors[doc] = f"error:{type(exc).__name__}"
            continue
        finally:
            sleep(1)
        better = [i for i in sorted(wanted) if texts[i].strip() and (not is_garbled(texts[i]) or sure.get(i, 0) >= UPRIGHT)
                  and unicodedata.normalize("NFC", texts[i]) != record["trang"][i]]
        for i in better:
            record["trang"][i] = unicodedata.normalize("NFC", texts[i])
        record.update(_clear(sure, record.get("trang_ro")))
        turned = {*record.get("doc_lai", {}).get("trang", []), *(i + 1 for i in better)}
        record["doc_lai"] = {"luc": now.isoformat(), "trang": sorted(turned), "cach": REREAD_WAY}
        store.save(record)
        files, pages_read, fixed = files + 1, pages_read + len(wanted), fixed + len(better)
    return {"files": files, "pages": pages_read, "fixed": fixed, "errors": errors, "pending": max(0, len(todo) - max_files)}


def _unread(record: dict) -> list[int]:
    """The pages OCR gave no word for, 1-based. trang_chua_doc lists every page with few accented letters, so an English page or a cover
    read well is in it too (20/12/2026): a listed page that has a word was read."""
    pages = record.get("trang") or []
    return [k for k in record.get("trang_chua_doc") or [] if not (0 < k <= len(pages) and re.search(r"[^\W\d_]{2}", pages[k - 1]))]


def scanned(record: dict) -> str:
    """Whether the filing's text came from a scan read by OCR: all of it, part of it, none, or a record that does not say."""
    ocr = record.get("ocr")
    if ocr is None:
        return "không rõ"
    return "không" if ocr == 0 else "tất cả" if ocr + len(_unread(record)) >= len(record.get("trang") or []) else "một phần"


def reading(record: dict) -> dict:
    """Cảnh báo chữ số OCR và trang hỏng (20/12/2026), worked out when asked: how the filing was read, the pages OCR gave no text for, and the
    pages it may have misread (hard_pages). 1-based."""
    return {"ban_quet": scanned(record), "trang_chua_doc": _unread(record),
            "trang_kho_doc": hard_pages(record)}


_GAPS = re.compile(r"\s{2,}|[^\S ]")  # the whitespace that is not already one plain space


def _folded_with_map(text: str) -> tuple[str, list[int]]:
    """The text folded (plain) with every run of whitespace as one space, and the index in the text of each folded character."""
    whole, out, where, at = plain(text), [], [], 0  # the whole text at once: an audit report's pages one character at a time took three seconds (02/01/2027)
    for gap in _GAPS.finditer(text):
        out += [whole[at:gap.start()], " "]
        where.extend(range(at, gap.start() + 1))
        at = gap.end()
    out.append(whole[at:])
    where.extend(range(at, len(text)))
    return "".join(out), where


def snippets(records: list[dict], keyword: str, *, width: int = 600, limit: int = 12, skip: int = 0) -> tuple[list[dict], bool]:
    """Passages around each match of the keyword (accents, case, line breaks and doubled spaces ignored), in the records' order, at
    most `limit` after the first `skip`; True when more matched than were returned. The passage is the page's own text, never the folded one."""
    needle = re.sub(r"\s+", " ", plain(unicodedata.normalize("NFC", keyword))).strip()[: width // 2]
    if not needle:
        return [], False
    found, passed = [], 0
    for rec in records:
        hard = set(hard_pages(rec))
        for number, page in enumerate(rec.get("trang") or [], start=1):
            page = unicodedata.normalize("NFC", page)
            folded, where = _folded_with_map(page)
            at, shown_to = 0, -1
            while (pos := folded.find(needle, at)) >= 0:
                at = pos + len(needle)
                origin = where[pos]
                if origin < shown_to:
                    continue
                if len(found) == limit:
                    return found, True
                start = max(0, origin - (width - len(needle)) // 2)
                shown_to = start + width
                if passed < skip:
                    passed += 1
                    continue
                text = re.sub(r"\s+", " ", page[start:start + width]).strip()
                found.append({"van_ban_id": rec.get("id"), "tieu_de": rec.get("tieu_de"), "ngay": rec.get("ngay"), "loai": rec.get("loai"), "trang": number,
                              "nguon": rec.get("nguon"), "doan": text, "ban_quet": scanned(rec), **({"trang_kho_doc": True} if number in hard else {})})
                shown_to = start + width
    return found, False
