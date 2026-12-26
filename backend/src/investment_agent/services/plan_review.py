"""Gia tốc đầu tư and Rà soát 6 tháng on Năm tài chính (spec 2026-12-26), read from the books the app already keeps: the ledger, Thu chi hằng
tháng, Kế hoạch tích sản, Góp vốn đều, Mục tiêu dòng tiền thụ động and Mục tiêu năm. Personal data; never sent to a model."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from investment_agent.domain.invest_rate import invest_rate
from investment_agent.repositories.personal import prefetch
from investment_agent.services.accumulation import RECORD as ACCUMULATION, read_data
from investment_agent.services.cashflow import RECORD as CASHFLOW
from investment_agent.services.contributions import PLAN as CONTRIBUTION_PLAN, cash_flows
from investment_agent.services.passive_income import RECORD as GOAL
from investment_agent.services.records import LedgerBook, read_version

LEDGER = ("ledger_events", "main")
REVIEW_REMINDED = ("settings", "half_review_reminded")
REVIEW_MONTHS, INDEX_WAIT_DAYS = (1, 7), 5
VERDICT = {"on_track": "Không thấp hơn kế hoạch: chưa cần đổi gì.", "goal": "Thấp hơn kế hoạch, phần lớn do thị trường: nên xem lại mục tiêu hoặc thời hạn.",
           "habits": "Thấp hơn kế hoạch, phần lớn do chọn mã, quản trị danh mục hoặc góp vốn: nên xem lại cách làm."}


def _payload(repo, owner, key) -> dict | None:
    record = read_version(repo, owner, *key, None)
    return record.payload if record else None


def _events(repo, owner) -> list:
    return list(LedgerBook(read_version(repo, owner, *LEDGER, None)).effective().events)


def invest_rate_view(repo, owner, *, today: date) -> dict:
    prefetch(getattr(repo, "authoritative", repo), owner, [LEDGER, CASHFLOW, ACCUMULATION])
    months = (_payload(repo, owner, CASHFLOW) or {}).get("months") or {}
    events = _events(repo, owner)
    first = f"{min(e.effective_at for e in events):%Y-%m}" if events else None
    bought = [(b.on, Decimal(b.amount)) for b in read_data(repo, owner)[0].buys]
    out = invest_rate(months, [*cash_flows(repo, owner), *bought], first_month=first, today=today)
    for row in out["years"]:  # the part bought outside the ledger, over the same months
        counted = {m for m in months if m.startswith(f"{row['year']}-") and first <= m < f"{today:%Y-%m}"}
        row["accumulation"] = format(sum((v for d, v in bought if f"{d:%Y-%m}" in counted), Decimal(0)), "f")
    return out


def _dated_flows(events: list, closes: dict, *, after: date, until: date) -> list[tuple[date, Decimal]]:
    out = []
    for e in events:
        if not after < e.effective_at <= until:
            continue
        if e.type in ("deposit", "withdrawal"):
            out.append((e.effective_at, Decimal(e.amount) * (1 if e.type == "deposit" else -1)))
        elif e.type == "opening_balance":  # its shares at that day's close; bridge_between has already refused a ledger without one
            out.append((e.effective_at, Decimal(e.cash) + sum((p.quantity * Decimal(str(closes[p.security_id][e.effective_at])) * 1000 for p in e.positions), Decimal(0))))
    return out


def _savings(repo, owner, months: list[str]) -> dict:
    """The savings rate over the period's months entered in Thu chi hằng tháng, beside the goal set for the year the period ends in."""
    have = (_payload(repo, owner, CASHFLOW) or {}).get("months") or {}
    got = [m for m in months if m in have]
    income = sum((Decimal(have[m]["income"]) for m in got), Decimal(0))
    spending = sum((Decimal(have[m]["spending"]) for m in got), Decimal(0))
    rate = format(((income - spending) / income).quantize(Decimal("0.0001"), ROUND_HALF_UP), "f") if income > 0 else None
    goal = (_payload(repo, owner, ("settings", f"year_goals_{months[-1][:4]}")) or {}).get("savings_rate")
    return {"rate": rate, "goal": goal, "months": len(got), "missing": [m for m in months if m not in have]}


def half_review_view(repo, owner, *, data_dir, today: date) -> dict:
    from investment_agent.domain.half_review import half_review, review_window
    from investment_agent.domain.month_bridge import bridge_between
    from investment_agent.market.leading import MacroStore
    from investment_agent.market.series import SeriesStore
    prefetch(getattr(repo, "authoritative", repo), owner, [LEDGER, CASHFLOW, GOAL, CONTRIBUTION_PLAN])
    missing = lambda reason, **more: {"status": "missing", "reason": reason, **more}  # noqa: E731
    events = _events(repo, owner)
    if not events:
        return missing("no_ledger")
    store = SeriesStore(Path(data_dir) / "trend-sources") if data_dir is not None else None
    index = {t.date(): v for t, v in store.read("VNINDEX-1d")} if store else {}
    first = min(e.effective_at for e in events)
    window = review_window(list(index), first_event=first, today=today)
    if window is None:
        last_month_known = any(d.isoformat()[:7] == (today.replace(day=1) - timedelta(days=1)).isoformat()[:7] for d in index)
        return missing("too_short" if last_month_known else "no_index")
    macro = MacroStore(Path(data_dir))
    goal, plan = _payload(repo, owner, GOAL), _payload(repo, owner, CONTRIBUTION_PLAN)
    deposits, cpi = macro.read("deposit_12m"), macro.read("vn_cpi_yoy")
    rate, rate_from = ((goal or {}).get("rate"), "goal") if (goal or {}).get("rate") else (deposits[-1]["value"], "deposit_12m") if deposits else (None, None)
    if rate is None:
        return missing("no_rate")
    symbols = {e.security_id for e in events if getattr(e, "security_id", None)} | {p.security_id for e in events if e.type == "opening_balance" for p in e.positions}
    closes = {s: {t.date(): v for t, v in store.read(f"{s}-1d")} for s in symbols}  # thousand đồng
    bridge = bridge_between(events, closes=closes, start=window["start"], end=window["end"])
    if bridge["status"] != "ok":
        return missing("no_prices", symbols=bridge["missing"])
    planned = [Decimal(plan["amount"]) if m >= plan["start"] else Decimal(0) for m in window["months"]] if plan else None
    out = half_review(start=Decimal(bridge["start"]), end=Decimal(bridge["end"]), flows=_dated_flows(events, closes, after=window["start"], until=window["end"]),
                      index=index, start_day=window["start"], end_day=window["end"], rate=Decimal(rate), planned=planned, months=window["months"])
    latest = cpi[-1] if cpi else None
    return {"status": "ok", "from": window["start"].isoformat(), "to": window["end"].isoformat(), "months": window["months"], "rate": rate, "rate_from": rate_from,
            **out, "savings": _savings(repo, owner, window["months"]),
            "inflation": {"assumed": (goal or {}).get("inflation"), "latest": latest["value"] if latest else None, "date": latest["date"] if latest else None}}


def review_remind_run(repo, owner, *, data_dir, today: date, send, request_id: str) -> dict:
    """Nhắc rà soát 6 tháng: one note in January and one in July, marked only once sent. It waits up to five days for VN-Index of the month just
    over; without a ledger there is nothing to review. No amounts in the note."""
    if today.month not in REVIEW_MONTHS:
        return {"due": None, "sent": False}
    due = f"{today:%Y-%m}"
    record = read_version(repo, owner, *REVIEW_REMINDED, None)
    if record and record.payload.get("month") == due:
        return {"due": None, "sent": False}
    view = half_review_view(repo, owner, data_dir=data_dir, today=today)
    if view["status"] != "ok":
        if view["reason"] == "no_ledger":
            return {"due": None, "sent": False}
        if view["reason"] == "no_index" and today.day <= INDEX_WAIT_DAYS:
            return {"due": due, "sent": False}
        body = "Phần tính chưa tính được vì còn thiếu số; trang ghi rõ thiếu gì."
    else:
        months = len(view["months"])
        body = VERDICT[view["verdict"]] + (f" Mới tính trên {months} tháng." if months < 6 else "")
    if not send(f"Rà soát 6 tháng {today:%d/%m/%Y}\n{body}\nXem ở Năm tài chính → Rà soát 6 tháng. So sánh, không phải khuyến nghị."):
        return {"due": due, "sent": False}
    repo.write(owner, *REVIEW_REMINDED, {"month": due}, expected_version=record.version if record else 0, request_id=request_id)
    return {"due": due, "sent": True}
