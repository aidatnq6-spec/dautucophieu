"""Corporate events of watched tickers (VNDirect's public events since Vnstock 6.0.0 dropped its free source in 11/2026; the
older Vnstock rows are still read): dividends, share issues, shareholder meetings, listings. Stored per ticker under data/events; Telegram reminders go out a few days before the date that
matters (ex-rights date, or the meeting day), once per event. Events without that date are shown but never reminded."""

import json
import os
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import httpx

from .general_ratios import RETRY_AFTER, RETRY_AT_MOST

REMINDED_KINDS = ("dividend_cash", "issue", "meeting")
_KIND = {"DIV": "dividend_cash", "ISS": "issue", "AGME": "meeting", "EGME": "meeting", "AIS": "listing"}


def _day(value) -> str | None:
    if value is None or value != value:  # None or NaN/NaT
        return None
    text = str(value)
    return text[:10] if len(text) >= 10 and text[4] == "-" else None


def _num(value) -> float | None:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return None if f != f else f


# VNDirect event types: (kind, Vietnamese name). Its own descriptions mix English in ("Bonus shares"), so the name is set here.
# A listing's date is the day the added shares start trading, not the day the listing takes effect (owner, 14/12/2026): KDH's ESOP 2025
# shares, listed from 13/08/2025 and locked for a year, show on 24/07/2026 (HOSE notice 1445/TB-SGDHCM); VNDirect calls LISTED "GD bổ
# sung". Its updateListed twin ("NY bổ sung") has no date and keeps the plain name.
LISTING_NAME, _OLD_LISTING = "Niêm yết bổ sung, ngày được giao dịch", "Niêm yết bổ sung"
_VND = {"DIVIDEND": ("dividend_cash", "Cổ tức bằng tiền"), "STOCKDIV": ("issue", "Cổ tức bằng cổ phiếu"), "KINDDIV": ("issue", "Thưởng cổ phiếu"),
        "ISSUE": ("issue", "Phát hành thêm"), "MEETING": ("meeting", "Họp ĐHCĐ"), "meetingRight": ("other", "Chốt quyền ĐHCĐ"),
        "LISTED": ("listing", LISTING_NAME), "updateListed": ("listing", _OLD_LISTING), "schedDiv": ("other", "Dự kiến cổ tức"),
        "schedIssue": ("other", "Dự kiến phát hành"), "noticed": ("other", "Nhắc nhở")}


def _vndirect(r: dict) -> dict:
    """One VNDirect event: effectiveDate is the ex-rights date of a dividend or issue and the day of a meeting; actualDate the
    payment day of a cash dividend. VNDirect gives no record date, so none is shown (not worked out from the ex-rights date)."""
    kind, name = _VND.get(str(r.get("type") or ""), ("other", str(r.get("typeDesc") or "Sự kiện")))
    effective = _day(r.get("effectiveDate"))
    key = effective if kind in ("dividend_cash", "issue", "meeting", "listing") else None
    note = str(r.get("note") or "").strip()
    ratio = _num(r.get("ratio"))
    return {"id": f"{str(r.get('code') or '').upper()}-{r.get('id')}", "symbol": str(r.get("code") or "").upper(), "code": str(r.get("type") or ""),
            "kind": kind, "title": f"{name} - {note}" if note else name, "key_date": key,
            "exright": effective if kind in ("dividend_cash", "issue") else None, "record": None,
            "payout": _day(r.get("actualDate")) if kind == "dividend_cash" else None,
            "ratio": ratio / 100 if ratio is not None else None, "value_per_share": _num(r.get("dividend")) if kind == "dividend_cash" else None}


def normalise(records: list[dict]) -> list[dict]:
    out = []
    for r in records:
        if "typeDesc" in r or "effectiveDate" in r:  # VNDirect
            out.append(_vndirect(r))
            continue
        code = str(r.get("event_code") or "")
        kind = "insider" if code.startswith("DD") else _KIND.get(code, "other")
        key = _day(r.get("display_date1")) if kind == "meeting" else _day(r.get("exright_date")) if kind in ("dividend_cash", "issue") \
            else _day(r.get("display_date1"))
        out.append({"id": f"{r.get('symbol')}-{r.get('id')}", "symbol": str(r.get("symbol") or "").upper(), "code": code, "kind": kind,
                    "title": str(r.get("event_title_vi") or ""), "key_date": key, "exright": _day(r.get("exright_date")),
                    "record": _day(r.get("record_date")), "payout": _day(r.get("payout_date")),
                    "ratio": _num(r.get("exercise_ratio")), "value_per_share": _num(r.get("value_per_share"))})
    return out


def named(e):
    """A stored event as named today: a LISTED event saved before 14/12/2026 under the older name gets the trading-day name."""
    title = e.get("title") if isinstance(e, dict) else None
    if e.get("code") == "LISTED" and isinstance(title, str) and (title == _OLD_LISTING or title.startswith(_OLD_LISTING + " - ")):
        return {**e, "title": LISTING_NAME + title[len(_OLD_LISTING):]}
    return e


class EventStore:
    def __init__(self, data_dir: Path):
        self.root = Path(data_dir) / "events"

    def _write(self, path: Path, payload) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)

    def save(self, symbol: str, events: list[dict], *, fetched_at: str) -> None:
        self._write(self.root / f"{symbol.upper()}.json", {"symbol": symbol.upper(), "fetched_at": fetched_at, "events": events})

    def read(self, symbol: str) -> dict | None:
        try:
            data = json.loads((self.root / f"{symbol.upper()}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        # files saved before 26/11/2026 hold VNDirect's English twin of each event as well; before 14/12/2026, the listing's older name
        return {**data, "events": [named(e) for e in data.get("events") or []
                                   if not (isinstance(e, dict) and str(e.get("id") or "").endswith("EN_GB"))]}

    def events(self, symbols: list[str]) -> list[dict]:
        return [e for s in symbols for e in ((self.read(s) or {}).get("events") or [])]

    def notified(self) -> set[str]:
        try:
            return set(json.loads((self.root / "_notified.json").read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return set()

    def mark_notified(self, ids: list[str]) -> None:
        self._write(self.root / "_notified.json", sorted(self.notified() | set(ids)))


def due_reminders(store: EventStore, *, symbols: list[str], today: date, days: int = 5) -> list[dict]:
    """Dated dividend, issue and meeting events from today to today+days that were not reminded yet."""
    done, end = store.notified(), (today + timedelta(days=days)).isoformat()
    due = [e for e in store.events(symbols) if e["kind"] in REMINDED_KINDS and e["key_date"] and today.isoformat() <= e["key_date"] <= end
           and e["id"] not in done]
    return sorted(due, key=lambda e: (e["key_date"], e["symbol"]))


def _vn(day: str | None) -> str:
    return f"{day[8:10]}/{day[5:7]}/{day[:4]}" if day else "chưa có ngày"


def _money(value: float) -> str:
    return f"{value:,.0f}".replace(",", ".")


def describe(e: dict) -> str:
    if e["kind"] == "meeting":
        return f"{e['title'].split(' - ', 1)[-1]}: họp {_vn(e['key_date'])}"
    parts = [e["title"].split(" - ", 1)[0] if e["kind"] == "dividend_cash" else e["title"], f"GDKHQ {_vn(e['exright'])}"]
    if e["kind"] == "dividend_cash" and e["value_per_share"]:
        parts.append(f"{_money(e['value_per_share'])} đ/cp")
    if e["record"]:
        parts.append(f"chốt {_vn(e['record'])}")
    if e["payout"]:
        parts.append(f"trả {_vn(e['payout'])}")
    return " · ".join(parts)


def render_reminders(events: list[dict], *, held: set[str], today: date) -> str:
    lines = [f"LỊCH SỰ KIỆN 5 NGÀY TỚI (từ {_vn(today.isoformat())})", ""]
    for e in sorted(events, key=lambda x: (x["symbol"] not in held, x["key_date"] or "", x["symbol"])):
        name = f"{e['symbol']} (đang nắm)" if e["symbol"] in held else e["symbol"]
        lines.append(f"- {name}: {describe(e)}")
    lines += ["", "Nguồn: VNDirect (sự kiện doanh nghiệp). Chỉ để theo dõi, không phải khuyến nghị."]
    return "\n".join(lines)


def stale(store: EventStore, symbol: str, *, now: datetime, max_age: timedelta = timedelta(hours=20)) -> bool:
    data = store.read(symbol)
    try:
        return data is None or now - datetime.fromisoformat(data["fetched_at"]) > max_age
    except (KeyError, TypeError, ValueError):
        return True


def events_run(data_dir: Path, *, fetch, notify, now: datetime, pace: float = 1.2, days: int = 5, sleep=time.sleep) -> dict:
    """Refresh stale tickers of the watchlist (one call each, paced), ask once more the few whose connection dropped, then remind the
    next `days` days once. notify(due) returns True only when the message went out; otherwise the same events are tried again next run."""
    from .watchlist import load_watchlist
    store, symbols = EventStore(data_dir), list(load_watchlist(Path(data_dir)).symbols)
    refreshed, errors, dropped = 0, {}, []

    def ask(symbol: str) -> None:
        nonlocal refreshed
        try:
            store.save(symbol, normalise(fetch(symbol)), fetched_at=now.isoformat())
            refreshed += 1
            errors.pop(symbol, None)
        except Exception as exc:  # one ticker failing never stops the others
            errors[symbol] = type(exc).__name__
            if isinstance(exc, httpx.TransportError):
                dropped.append(symbol)

    for symbol in symbols:
        if not stale(store, symbol, now=now):
            continue
        ask(symbol)
        if pace:
            sleep(pace)
    if 0 < len(dropped) <= RETRY_AT_MOST:  # as for the general ratios: more than a few is the source being down
        for i, symbol in enumerate(list(dropped)):
            sleep(pace if i else RETRY_AFTER)
            ask(symbol)
    due = due_reminders(store, symbols=symbols, today=now.date(), days=days)
    reminded = 0
    if due and notify is not None and notify(due):
        store.mark_notified([e["id"] for e in due])
        reminded = len(due)
    return {"status": "ok", "refreshed": refreshed, "errors": errors, "reminded": reminded}
