"""Cấp độ tài chính 1–8 (spec 2026-12-26): the figures the books already hold, the owner's tick for level 8 (`settings/financial_level_gives`),
and the level kept once a month (`settings/financial_level`). Personal data; never sent to a model."""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from investment_agent.domain.deposit_book import maturity_ladder
from investment_agent.domain.financial_level import financial_level, level_change
from investment_agent.domain.property_book import PropertyBook, rent_now
from investment_agent.market.leading import MacroStore
from investment_agent.repositories.personal import prefetch
from investment_agent.services import cashflow
from investment_agent.services.deposit_book import RECORD as DEPOSIT_BOOK, book_quotes, ledger_cash, read_book
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.passive_income import RECORD as GOAL, income_now
from investment_agent.services.property_book import RECORD as PROPERTY_BOOK, property_view
from investment_agent.services.records import read_version

GIVES, MONTHS, WEALTH_CHECK = ("settings", "financial_level_gives"), ("settings", "financial_level"), ("settings", "wealth_check")
VN = ZoneInfo("Asia/Ho_Chi_Minh")
SHOWN = 12
LEVEL_NAME = {1: "Phụ thuộc tài chính", 2: "Có khả năng thanh toán", 3: "Ổn định tài chính", 4: "Không nợ", 5: "An toàn tài chính", 6: "Độc lập tài chính",
              7: "Tự do tài chính", 8: "Hạnh phúc tài chính"}


def monthly_flow(repo, owner, today: date) -> tuple[Decimal | None, Decimal | None, dict | None]:
    """(income, spending, where from): the average of the last closed months of Thu chi hằng tháng, else Sức khỏe tài chính."""
    stored = read_version(repo, owner, *cashflow.RECORD, None)
    average = cashflow.cashflow_view(stored.payload if stored else None, today=today, birth_year=None)["average"]
    if average:
        return Decimal(average["income"]), Decimal(average["spending"]), {"source": "cashflow", "months": average["months"]}
    typed = read_version(repo, owner, *WEALTH_CHECK, None)
    if typed:
        return Decimal(typed.payload["income"]), Decimal(typed.payload["expenses"]), {"source": "wealth_check", "months": []}
    return None, None, None


def _compute(repo, owner, *, data_dir, market, now: datetime) -> dict:
    today = now.astimezone(VN).date()
    prefetch(getattr(repo, "authoritative", repo), owner, [GIVES, MONTHS, WEALTH_CHECK, GOAL, PROPERTY_BOOK, DEPOSIT_BOOK, cashflow.RECORD, ("ledger_events", "main")])
    record = lambda key: (lambda r: r.payload if r else None)(read_version(repo, owner, *key, None))  # noqa: E731
    income, spending, source = monthly_flow(repo, owner, today)
    book, _ = read_book(repo, owner)
    quick = Decimal(maturity_ladder(book, ledger_cash=ledger_cash(repo, owner), today=today)["cash_equivalent"]) if book else None
    property_book, goal = record(PROPERTY_BOOK), record(GOAL)
    view = property_view(repo, owner, market=market, data_dir=data_dir, now=now)
    picture = view["picture"]
    known = property_book is not None and picture["complete"]  # a book never entered is not the same as no debt
    property_reason = "no_property_book" if property_book is None else "no_tower" if picture["financial"] is None else "property_incomplete"
    quotes = book_quotes(data_dir, market)
    deposits = MacroStore(Path(data_dir)).read("deposit_12m") if data_dir is not None else []
    budget = budget_view(repo, owner, quotes=quotes)[0]
    earned = income_now(repo, owner, budget=budget, goal=goal, deposit_rate=deposits[-1]["value"] if deposits else None, quotes=quotes, data_dir=data_dir, today=today)
    rent, rent_missing = rent_now(PropertyBook.model_validate(property_book) if property_book else PropertyBook())
    own = lambda key: Decimal(goal[key]) if goal and goal.get(key) else None  # noqa: E731
    number = lambda key: Decimal(picture[key]) if known else None  # noqa: E731
    out = financial_level(income=income, spending=spending, quick=quick, net_worth=number("net_worth"), debt=number("debt"), financial=number("financial"),
                          passive=Decimal(earned["total"]) + rent if earned else None, independent=own("independent"), freedom=own("freedom"),
                          gives=bool((record(GIVES) or {}).get("gives")),
                          reasons={"cashflow": "no_cashflow", "quick": "no_deposit_book", "property": property_reason,
                                   "passive": "no_tower" if not budget.get("pyramid") else "no_deposit_rate"})
    missing = [*picture["property_missing"], *picture["debt_missing"], *picture["insurance_missing"], *picture["ventures_missing"]]
    return {**out, "spending_from": source, "rent": format(rent, "f"), "rent_missing": rent_missing, "property_missing": missing, "unpriced": view["unpriced"]}


def level_view(repo, owner, *, data_dir, market, now: datetime) -> dict:
    out = _compute(repo, owner, data_dir=data_dir, market=market, now=now)
    gives, kept = read_version(repo, owner, *GIVES, None), read_version(repo, owner, *MONTHS, None)
    months = kept.payload["months"] if kept else {}
    month = f"{now.astimezone(VN):%Y-%m}"
    return {**out, "version": gives.version if gives else 0, "gives": bool(gives and gives.payload.get("gives")),
            "change": level_change(months, level=out["level"], month=month),
            "history": [{"month": k, "level": v["level"], "in_debt": v.get("in_debt")} for k, v in sorted(months.items())][-SHOWN:]}


def told_level(kept: dict) -> int | None:
    """The level last said (or taken as the start); before notes were added, the last month's."""
    if "told" in kept:
        return kept["told"]
    months = kept.get("months") or {}
    return months[max(months)]["level"] if months else None


def _note(out: dict, before: int, today: date) -> str:
    level = out["level"]
    lines = [f"Cấp độ tài chính {today:%d/%m/%Y}",
             f"{'Lên' if level > before else 'Xuống'} cấp {level}: {LEVEL_NAME[level]}{', còn nợ' if out['in_debt'] and level > 1 else ''} (trước là cấp {before})."]
    if level < before and out["next"]:
        lines.append(f"Điều kiện chưa đạt gần nhất: cấp {out['next']} ({LEVEL_NAME[out['next']]}).")
    return "\n".join([*lines, "Xem điều kiện từng cấp ở Hồ sơ → Dòng tiền & mục tiêu. So sánh, không phải khuyến nghị."])


def level_snapshot_run(repo, owner, *, data_dir, market, now: datetime, request_id: str, send=lambda text: False) -> dict:
    """This month's level, overwritten once a day so the month keeps its last day. No level: nothing written, never a guess.

    A level other than the one last said is told on the second day it is read, so a price moving about a threshold sends nothing; the first
    level is only kept, and a note that could not go out is tried again the next day. No amounts in the note."""
    today = now.astimezone(VN).date()
    month = f"{today:%Y-%m}"
    record = read_version(repo, owner, *MONTHS, None)
    kept = record.payload if record else {}
    months = dict(kept.get("months") or {})
    if months.get(month, {}).get("taken_on") == today.isoformat():
        return {"month": month, "written": False}
    out = _compute(repo, owner, data_dir=data_dir, market=market, now=now)
    level = out["level"]
    if level is None:
        return {"month": month, "written": False, "reason": out["status"]}
    told, waiting = told_level(kept), None
    sent = False
    if told is None:
        told = level
    elif level != told:
        sent = kept.get("waiting") == level and bool(send(_note(out, told, today)))
        told, waiting = (level, None) if sent else (told, level)
    months[month] = {"taken_on": today.isoformat(), "level": level, "in_debt": out["in_debt"]}
    repo.write(owner, *MONTHS, {"months": months, "told": told, "waiting": waiting}, expected_version=record.version if record else 0, request_id=request_id)
    return {"month": month, "written": True, "told": sent}
