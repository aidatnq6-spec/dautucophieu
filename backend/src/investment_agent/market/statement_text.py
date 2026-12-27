"""Kho toàn văn BCTC (owner, 21/12/2026; docs/superpowers/specs/2026-12-21-bao-cao-bo-phan-design.md).

The latest audited annual statements of each watched ticker (the file Ý kiến kiểm toán read, from CafeF), read whole once (OCR for a scan)
and kept page by page as read in data/bctc-text/<MÃ>/<năm>.json.gz, so the notes (Báo cáo bộ phận and the ones after it) are read from it
without OCR again. A new source file for the year is read again. Run apart from the evening, at the end of the 08:30 slot, within a time
budget. Public filings only; nothing summarised.
"""

import gzip
import json
import re
import unicodedata
from pathlib import Path

from .audit_opinions import DIR as AUDIT_DIR
from .audit_opinions import MAX_ATTEMPTS, AuditStore
from .filings import MAX_BYTES, ROBOTS_NO, _robots

DIR = "bctc-text"
BUDGET_SECONDS, FILE_SECONDS = 1800, 300  # owner, 21/12/2026: at most 30 minutes a day, five minutes a file
_SYMBOL = re.compile(r"^[A-Z0-9]{3,10}$")


def _path(data_dir: Path, ma: str, nam: str) -> Path:
    return Path(data_dir) / DIR / ma / f"{nam}.json.gz"


def read_text(data_dir: Path, ma: str, nam: str | None = None) -> dict | None:
    """The kept text of the ticker's year (its latest year kept when none is given), or None."""
    if not _SYMBOL.fullmatch(ma or ""):
        return None
    if nam is None:
        folder = Path(data_dir) / DIR / ma
        years = sorted(p.name[:4] for p in folder.glob("*.json.gz")) if folder.is_dir() else []
        if not years:
            return None
        nam = years[-1]
    path = _path(data_dir, ma, nam)
    if not path.is_file():
        return None
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    tmp.replace(path)


def _state_path(data_dir: Path) -> Path:
    return Path(data_dir) / DIR / "_state.json"


CAFEF_DAYS = 30  # Kho toàn văn năm cũ: a ticker's CafeF list is asked again after a month, not every day
MIN_PAGES = 20  # owner, 25/12/2026: a file of fewer pages holds the tables without the notes (DGW 2023: 7; the next shortest kept: 31)


def _older_files(data_dir: Path, ma: str, need: list[str], audit: AuditStore, state: dict, get_text, robots: dict, sleep, now, errors: dict,
                 skipped: dict) -> list[tuple]:
    """Kho toàn văn năm cũ (owner, 23/12/2026): the files giving the needed years not kept yet, a file giving its own year and, from its
    prior-year column, the year before; the year's own file first, else the next year's; from the audit store, else CafeF's list. A file
    kept with fewer than MIN_PAGES pages gives no year and is not read again until its source changes."""
    from datetime import date

    from .audit_opinions import CAFEF_URL, _pick
    folder = Path(data_dir) / DIR / ma
    covered, short = set(), {}
    for nam in (p.name[:4] for p in (folder.glob("*.json.gz") if folder.is_dir() else [])):
        text = read_text(data_dir, ma, nam) or {}
        if len(text.get("trang") or []) < MIN_PAGES:
            short[nam] = text.get("nguon")
        else:
            covered |= {nam, str(int(nam) - 1)}
    years = (audit.read(ma) or {}).get("years") or {}
    if years and max(years) not in short:
        covered |= {max(years), str(int(max(years)) - 1)}  # the latest file, read first
    need = sorted({y for y in need if y.isdigit() and y not in covered}, reverse=True)
    if not need:
        return []
    files = {n: (r.get("nguon"), r.get("tieu_de")) for n, r in years.items()
             if r.get("nguon") and r["nguon"] != short.get(n)}
    if any(y not in files and str(int(y) + 1) not in files for y in need):
        listed = state.get(f"{ma}/cafef") or {}
        if not listed or (now.date() - date.fromisoformat(listed["ngay"])).days >= CAFEF_DAYS:
            url = CAFEF_URL.format(ma=ma)
            if not _robots(url, get_text, robots):
                skipped[f"{ma} cafef"] = ROBOTS_NO
                return []
            try:
                rows = json.loads(get_text(url)).get("Data") or []
            except Exception as exc:  # noqa: BLE001 - one ticker's list failing never stops the others
                errors[f"{ma} cafef"] = f"error:{type(exc).__name__}"
                return []
            finally:
                sleep(1)
            listed = {"ngay": now.date().isoformat(), "nam": {r["nam"]: [r["url"], r["nhan"]] for r in _pick(rows, r"CN/(\d{4})", "kiem toan", 99)}}
            state[f"{ma}/cafef"] = listed
        files = {**{n: tuple(v) for n, v in listed["nam"].items() if v[0] != short.get(n)}, **files}
    out = []
    for y in need:
        if y in covered:
            continue
        nam = y if y in files else str(int(y) + 1) if str(int(y) + 1) in files else None
        if nam is None:
            continue
        covered |= {nam, str(int(nam) - 1)}
        url, title = files[nam]
        seen = state.get(f"{ma}/{nam}") or {}
        if (read_text(data_dir, ma, nam) or {}).get("nguon") == url or (
                seen.get("nguon") == url and (seen.get("skipped") or seen.get("attempts", 0) >= MAX_ATTEMPTS)):
            continue
        out.append((ma, nam, url, title))
    return out


def sync_statement_texts(data_dir: Path, symbols: list[str], *, get_text, get_bytes, read_all, now, clock=None, sleep=None,
                         budget_seconds: float = BUDGET_SECONDS, file_seconds: float = FILE_SECONDS,
                         wanted: dict[str, list[str]] | None = None) -> dict:
    """Read whole, within the budget, the latest annual file of each ticker not kept yet (or whose source changed); read_all(bytes) ->
    every page's text. A file failing is tried on three days, a file over 30 MB never; one that raises StillReading (new pages read, more
    left) goes on the next day, uses up no try and is told in "dang_doc". wanted: the years of a ticker whose notes need
    its statement (market/fin_income_notes.wanted_years), read after every latest file (_older_files)."""
    import time

    from investment_agent.insights.whole_file import StillReading, why
    clock, sleep = clock or time.monotonic, sleep or time.sleep
    start = clock()
    audit = AuditStore(Path(data_dir) / AUDIT_DIR)
    state_path = _state_path(data_dir)
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    robots, errors, skipped, reading, todo = {}, {}, {}, {}, []

    def save_state():
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    for ma in symbols:
        if not _SYMBOL.fullmatch(ma or ""):
            continue
        years = (audit.read(ma) or {}).get("years") or {}
        if not years:
            continue
        nam = max(years)
        url = years[nam].get("nguon")
        if not url or (read_text(data_dir, ma, nam) or {}).get("nguon") == url:
            continue
        seen = state.get(f"{ma}/{nam}") or {}
        if seen.get("nguon") == url and (seen.get("skipped") or seen.get("attempts", 0) >= MAX_ATTEMPTS):
            continue
        todo.append((ma, nam, url, years[nam].get("tieu_de")))
    place = {s: i for i, s in enumerate(symbols)}  # the caller's order: the tickers held first
    for ma, need in sorted((wanted or {}).items(), key=lambda w: (place.get(w[0], len(place)), w[0])):
        if _SYMBOL.fullmatch(ma or ""):
            todo += _older_files(data_dir, ma, need, audit, state, get_text, robots, sleep, now, errors, skipped)
    save_state()
    read, tried = 0, 0
    for ma, nam, url, title in todo:
        if budget_seconds - (clock() - start) < file_seconds:
            break
        tried += 1
        label, key = f"{ma} {nam}", f"{ma}/{nam}"
        if not _robots(url, get_text, robots):
            skipped[label] = ROBOTS_NO
            continue
        entry = state.get(key) if (state.get(key) or {}).get("nguon") == url else {"nguon": url}
        entry["attempts"] = entry.get("attempts", 0) + 1
        state[key] = entry
        save_state()
        try:
            data = get_bytes(url)
            if len(data) > MAX_BYTES:
                entry["skipped"] = skipped[label] = "tệp quá 30 MB"
                save_state()
                continue
            pages = [unicodedata.normalize("NFC", p) for p in read_all(data)]
        except StillReading as exc:
            entry["attempts"] -= 1
            save_state()
            reading[label] = str(exc)
            continue
        except Exception as exc:  # noqa: BLE001 - one file failing never stops the others
            errors[label] = why(exc)
            continue
        finally:
            sleep(1)
        _write(_path(data_dir, ma, nam), {"ma": ma, "nam": nam, "nguon": url, "tieu_de": title, "lay_luc": now.isoformat(), "trang": pages})
        state.pop(key, None)
        save_state()
        read += 1
    return {"read": read, "errors": errors, "skipped": skipped, "pending": len(todo) - tried} | ({"dang_doc": reading} if reading else {})
