"""Statement figures, cash dividends and share issues per ticker (Vnstock free tier) for the reference valuation.

Only what the valuation needs is kept: parent-company profit after tax, basic EPS and equity, by year and by
quarter; cash dividends per share and share-issue ratios from company events (ex-right dates). Amounts are
decimal strings in đồng, one JSON file per ticker under data/fundamentals.
"""

import json
import os
import re
import time
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

import httpx

NPAT, EPS, EQUITY = "IS_PROFIT_AFTER_TAX_FOR_SHAREHOLDERS_OF_PARENT_COMPANY", "IS_BASIC_EARNINGS_PER_SHARE", "BS_EQUITY"
NET_PROFIT = "IS_NET_PROFIT_AFTER_TAX"  # securities firms report only this line, and no EPS
# Annual lines for Chất lượng báo cáo (F-Score and the warning signs); the free tier's cash flow statement has totals only.
ANNUAL = {"IS_NET_REVENUE": "revenue", "IS_GROSS_PROFIT": "gross_profit", "IS_SELLING_EXPENSES": "selling",
          "IS_GENERAL_AND_ADMINISTRATIVE_EXPENSES": "admin", NET_PROFIT: "profit", "BS_TOTAL_ASSETS": "total_assets",
          "BS_SHORT_TERM_ASSETS": "current_assets", "BS_SHORT_TERM_LIABILITIES": "current_liabilities",
          "BS_LONG_TERM_LIABILITIES": "long_liabilities", "BS_SHORT_TERM_RECEIVABLES": "receivables",
          "CF_NET_CASH_FLOWS_FROM_OPERATING_ACTIVITIES": "cfo"}
# Share issues by kind, from the event titles: bonus shares and stock dividends raise no money; rights, placements and ESOP do.
_ISSUE_KINDS = (("bonus", re.compile(r"cổ phiếu thưởng|cổ tức bằng cổ phiếu", re.I)),
                ("raise", re.compile(r"quyền mua|riêng lẻ|chào bán|CBCNV|ESOP|người lao động", re.I)))
_CASH = re.compile(r"tiền mặt.*?([\d][\d.,]*)\s*VND", re.I)
_RATIO = re.compile(r"tỉ lệ\s*([\d]+(?:[.,]\d+)?)\s*%", re.I)
_SYMBOL = re.compile(r"^[A-Z0-9]{1,10}$")


def _num(value) -> str | None:
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return format(d.normalize(), "f") if d.is_finite() else None


def _by_period(rows: list[dict], names: dict[str, str]) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for r in rows:
        key = names.get(str(r.get("id")))
        value = _num(r.get("value")) if key else None
        if value is not None:
            out.setdefault(str(r["period"]), {})[key] = value
    for figures in out.values():  # parent-company profit when reported, otherwise net profit
        net = figures.pop("net_profit", None)
        if "npat" not in figures and net is not None and "npat" in names.values():
            figures["npat"] = net
    return dict(sorted(out.items()))


def _day(value) -> str | None:
    if value is None or str(value) in ("NaT", "nan", "None", ""):
        return None
    return value.date().isoformat() if hasattr(value, "date") else str(value)[:10]


def _events(rows: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    dividends, issues, kinds = [], [], []
    for r in rows:
        day, title = _day(r.get("exright_date")), str(r.get("event_title_vi") or "")
        if day is None:
            continue
        if r.get("event_code") == "DIV" and (m := _CASH.search(title)):
            dividends.append({"date": day, "cash": _num(m.group(1).replace(",", "").replace(".", ""))})
        elif r.get("event_code") == "ISS":
            ratio = _num(Decimal(m.group(1).replace(",", ".")) / 100) if (m := _RATIO.search(title)) else None
            if ratio is not None:
                issues.append({"date": day, "ratio": ratio})
            kinds.append({"date": day, "kind": next((k for k, p in _ISSUE_KINDS if p.search(title)), "other"), "ratio": ratio})
    return (sorted(dividends, key=lambda d: d["date"]), sorted(issues, key=lambda d: d["date"]),
            sorted(kinds, key=lambda d: (d["date"], d["kind"])))


def build_record(symbol: str, frames: dict, fetched_at: datetime) -> dict:
    dividends, issues, share_issues = _events(frames["events"])
    overview = (frames.get("overview") or [{}])[0]
    return {"symbol": symbol.upper(), "fetched_at": fetched_at.isoformat(), "source": "vnstock:vci",
            "years": _by_period(frames["income_year"] + frames["balance_year"], {NPAT: "npat", NET_PROFIT: "net_profit", EPS: "eps", EQUITY: "equity"}),
            "quarters": _by_period(frames["income_quarter"] + frames["balance_quarter"], {NPAT: "npat", NET_PROFIT: "net_profit", EQUITY: "equity"}),
            "annual": _by_period(frames["income_year"] + frames["balance_year"] + frames.get("cash_year", []), ANNUAL),
            "dividends": dividends, "issues": issues, "share_issues": share_issues,
            # Listed shares from the company overview: the share count when no EPS is reported (securities firms).
            "shares_outstanding": _num(overview.get("outstanding_shares"))}


class FundamentalsStore:
    def __init__(self, root: Path):
        self.root = Path(root)

    def _path(self, symbol: str) -> Path:
        if not _SYMBOL.fullmatch(symbol.upper()):
            raise ValueError("invalid symbol")
        return self.root / f"{symbol.upper()}.json"

    def read(self, symbol: str) -> dict | None:
        from .goodwill_notes import with_goodwill
        path = self._path(symbol)
        record = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
        return with_goodwill(record, self.root.parent, symbol.upper(), {"annual": "years"})  # from 2026 (Thông tư 99, 29/12/2026)

    def save(self, record: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self._path(record["symbol"])
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)

    def stale(self, symbols: list[str], *, now: datetime, max_age_days: int) -> list[str]:
        """Tickers to refresh: never fetched first, then the oldest beyond max_age_days."""
        ages = []
        for s in symbols:
            rec = self.read(s)
            fetched = datetime.fromisoformat(rec["fetched_at"]) if rec else None
            if fetched is None or (now - fetched).days >= max_age_days:
                ages.append((fetched is not None, fetched or now, s))
        return [s for _, _, s in sorted(ages)]


PACE_SECONDS, RETRY_WAIT_SECONDS, DROPPED_WAIT_SECONDS = 15, 65, 10


SHARES_AGREE = Decimal("0.001")  # two sources within 0.1% count as the same figure


def _agree(a: str | None, b: str | None) -> bool:
    return a is not None and b is not None and abs(Decimal(a) / Decimal(b) - 1) <= SHARES_AGREE


def cross_checked_shares(record: dict | None) -> str | None:
    """The stored shares outstanding when HOSE and VNDirect agreed on them at the last sync (owner, 18/12/2026: the reference valuation's
    share count); None when the two sources disagree or the record was never checked."""
    check = (record or {}).get("shares_check") or {}
    return (record or {}).get("shares_outstanding") if _agree(check.get("hose"), check.get("vndirect")) else None


def confirmed_by_document(record: dict | None) -> str | None:
    """The stored shares outstanding when a published document gave one source's count while the other lagged (owner, 25/12/2026; share_docs)."""
    record = record or {}
    check, count = record.get("shares_check") or {}, (record.get("shares_document") or {}).get("shares")
    return count if count and count == record.get("shares_outstanding") and count in (check.get("hose"), check.get("vndirect")) else None


def confirmed_by_issue(record: dict | None) -> str | None:
    """The stored shares outstanding when they are VNDirect's, already with a free issue HOSE has not listed (owner, 25/12/2026)."""
    record = record or {}
    count = (record.get("shares_issue") or {}).get("shares")
    return count if count and count == record.get("shares_outstanding") == (record.get("shares_check") or {}).get("vndirect") else None


def sources_disagree(check: dict | None) -> bool:
    check = check or {}
    return bool(check.get("hose") and check.get("vndirect")) and not _agree(check["hose"], check["vndirect"])


def decide_shares(held: str | None, hose: str | None, vndirect: str | None) -> tuple[str | None, dict]:
    """The shares outstanding to keep. No single source is right every time (11/2026: VNDirect's count lagged SHB's issue, HOSE's
    lagged TCB's bonus shares), so a held count changes only when HOSE and VNDirect agree on the new one; HOSE alone sets a ticker's
    first count. When they disagree the held count stays and the check says so; settle_shares then looks for a
    document or a free issue that settles it."""
    check = {"held": held, "hose": hose, "vndirect": vndirect}
    if held is None:
        new = hose or vndirect
        return new, {**check, "decision": "hose" if hose else "vndirect" if vndirect else "none"}
    if hose is not None and hose == vndirect != held:  # the same to the share: taken however close the held one is (owner, 26/12/2026)
        return hose, {**check, "decision": "both_sources"}
    if hose is not None and _agree(hose, held):
        return held, {**check, "decision": "unchanged"}
    if _agree(hose, vndirect):
        return hose, {**check, "decision": "both_sources"}
    return held, {**check, "decision": "conflict" if hose is not None else "unchanged"}


ISSUE_DAYS = 120  # how long an ex-date may explain HOSE's lag; after that the two counts are a dispute again


def _free_issue(hose: str, vndirect: str, share_issues: list[dict], today) -> dict | None:
    """The latest bonus issues or stock dividends past their ex-date that take HOSE's count to VNDirect's. The price is already adjusted from
    the ex-date, so the count must hold them too. An issue the holders pay for ends the search: how much is bought is known only later."""
    factor, first = Decimal(1), None
    past = [i for i in share_issues if (today - timedelta(days=ISSUE_DAYS)).isoformat() <= i["date"] <= today.isoformat()]
    for issue in sorted(past, key=lambda i: i["date"], reverse=True):
        if issue.get("kind") != "bonus" or not issue.get("ratio"):
            return None
        first = first or issue["date"]
        factor *= 1 + Decimal(issue["ratio"])
        if _agree(vndirect, str(Decimal(hose) * factor)):
            return {"shares": vndirect, "ngay": first, "ty_le": format((factor - 1).normalize(), "f")}
    return None


def settle_shares(previous: dict | None, hose: str | None, vndirect: str | None, share_issues: list[dict], today) -> dict:
    """The record's share fields after a sync (owner, 25/12/2026: either source may lag). When the two sources disagree: the count a document
    gave, while the source that lagged has not moved since; else VNDirect's when a free issue explains it; else the held count, with the day
    the dispute was first seen."""
    previous = previous or {}
    shares, check = decide_shares(previous.get("shares_outstanding"), hose, vndirect)
    out = {"shares_vndirect": vndirect, "shares_outstanding": shares, "shares_check": check}
    if not sources_disagree(check):
        return out
    doc, before = previous.get("shares_document"), previous.get("shares_check") or {}
    if doc and doc["shares"] in (hose, vndirect):
        other = "vndirect" if doc["shares"] == hose else "hose"
        lagging = doc.get("other") or before.get(other)
        if lagging in (None, check[other]):
            return {**out, "shares_outstanding": doc["shares"], "shares_check": {**check, "decision": "document"}, "shares_document": doc}
    if issue := _free_issue(hose, vndirect, share_issues, today):
        return {**out, "shares_outstanding": vndirect, "shares_check": {**check, "decision": "issue"}, "shares_issue": issue}
    return {**out, "shares_conflict_since": previous.get("shares_conflict_since") or today.isoformat()}


def _with_retry(call, sleep):
    try:
        return call()
    except Exception as exc:
        from .trend import _permanent
        if _permanent(exc):  # a disabled release or a missing key: no wait cures it (Vnstock 6.0.0, 11/2026)
            raise
        # a dropped connection needs only a moment; anything else is usually the 60-calls-per-minute limit
        sleep(DROPPED_WAIT_SECONDS if isinstance(exc, httpx.TransportError) else RETRY_WAIT_SECONDS)
        return call()


def latest_quarter(record: dict) -> str | None:
    with_profit = [q for q, f in record.get("quarters", {}).items() if f.get("npat") is not None]
    return max(with_profit) if with_profit else None


def _quarter_seen(record: dict, previous: dict | None, today) -> dict | None:
    """The latest quarter with profit and the day it first appeared here (kept while the quarter stays the same)."""
    quarter = latest_quarter(record)
    if quarter is None:
        return None
    seen = (previous or {}).get("latest_quarter_seen")
    return seen if seen and seen.get("quarter") == quarter else {"quarter": quarter, "on": today.isoformat()}


_PERIOD_KEYS = ("years", "quarters", "annual")


def _keep_older_periods(record: dict, previous: dict | None) -> dict:
    """The free tier returns only the latest eight periods: periods already stored stay, and a period returned again is replaced."""
    for key in _PERIOD_KEYS:
        record[key] = dict(sorted({**(previous or {}).get(key, {}), **record[key]}.items()))
    return record


def sync_fundamentals(store: "FundamentalsStore", series, symbols: list[str], *, provider, now, limit: int | None,
                      max_age_days: int = 7, sleep=time.sleep, first: list[str] | None = None) -> dict:
    """Refresh statements (and 8 years of daily closes for year-end prices) for the stalest tickers, paced for the rate limit. first:
    tickers refreshed whatever their age and all of them (a quarter newer than the record is stored); the others get what is left of
    the limit, since a ticker takes 5 s or more here (HOSE answers slowly, 27/12/2026)."""
    first = list(first or [])
    todo = [s for s in store.stale(symbols, now=now, max_age_days=max_age_days) if s not in first]
    todo = first + (todo if limit is None else todo[:max(limit - len(first), 0)])
    updated, errors, today, conflicts = [], {}, now.date(), []
    pace = getattr(provider, "pace_seconds", PACE_SECONDS)  # a source without a rate limit asks for less (VNDirect: 1 s)
    for i, sym in enumerate(todo):
        if i:
            sleep(pace)
        try:
            built = (_with_retry(lambda: provider.record(sym, now), sleep) if hasattr(provider, "record")  # VNDirect since 11/2026
                     else build_record(sym, _with_retry(lambda: provider.fundamentals_frames(sym), sleep), now))
            key = f"{sym}-1d"
            start = today - timedelta(days=2920 if len(series.read(key)) < 400 else 60)
            series.upsert(key, _with_retry(lambda: provider.fetch_closes(sym, start, today, interval="1D", index=False), sleep))
            previous = store.read(sym)
            record = _keep_older_periods(built, previous)
            if previous and built.get("source") == "vndirect:finfo":  # figures VNDirect lacks (a bank's annual lines) stay as fetched before
                for key in ("years", "quarters", "annual"):
                    for period, old in (previous.get(key) or {}).items():
                        if period in record.get(key, {}):
                            record[key][period] = {**old, **record[key][period]}
                # Kiểm thuyết minh năm (23/12/2026): notes the check now leaves out do not come back from the record before
                for period, why in (built.get("notes_years_off") or {}).items():
                    for block, keys in (("cash", ("cash_on_hand", "cash_notes_total")), ("fin", ("fin_interest", "fin_dividends", "fin_bond_interest"))):
                        if block in why:
                            for k in keys:
                                record.get("annual", {}).get(period, {}).pop(k, None)
                # Thuyết minh doanh thu tài chính từ kho toàn văn BCTC (23/12/2026): kept only while this fetch found it
                for period, row in (record.get("annual") or {}).items():
                    if "fin_received_bctc" in row and period not in (built.get("notes_years_bctc") or {}):
                        row.pop("fin_received_bctc")
            if built.get("source") == "vndirect:finfo":
                for key in ("shares_document", "shares_issue", "shares_conflict_since"):
                    record.pop(key, None)
                record.update(settle_shares(previous, built.get("shares_hose"), built.get("shares_outstanding"), built.get("share_issues") or [], today))
                if "shares_conflict_since" in record:  # system_health reminds after 14 days
                    conflicts.append(sym)
            record["latest_quarter_seen"] = _quarter_seen(record, previous, today)
            store.save(record)
            updated.append(sym)
        except Exception as exc:  # one ticker never stops the others
            errors[sym] = f"error:{type(exc).__name__}"
    return {"updated": updated, "errors": errors, **({"shares_conflicts": conflicts} if conflicts else {})}
