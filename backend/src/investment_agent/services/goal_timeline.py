"""Trục thời gian các mục tiêu lớn: the saved plan's record, the savings it is set against, and the one line of Việc cần xem when a goal will be
short of money on its day (owner, 20/12/2026). Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

from investment_agent.domain.goal_timeline import GoalPlan, timeline
from investment_agent.domain.property_book import PropertyBook, loan_payment, payments_by_month
from investment_agent.notifications.render import vnd
from investment_agent.services.cashflow import RECORD as CASHFLOW, closed_months
from investment_agent.services.records import read_version

RECORD = ("settings", "goal_timeline")
KIND = "goal_short"


def average_savings(stored: dict | None, today: date) -> dict | None:
    """Income less spending, averaged over the last closed months; None without any. Below zero is shown as it is."""
    keys = closed_months(stored or {}, today)
    if not keys:
        return None
    total = sum((Decimal(stored["months"][k]["income"]) - Decimal(stored["months"][k]["spending"]) for k in keys), Decimal(0))
    return {"amount": format((total / len(keys)).quantize(Decimal(1), ROUND_HALF_UP), "f"), "months": keys}


def short_line(repo, owner, book: PropertyBook | None, today: date) -> str | None:
    """None without a saved plan, without a monthly amount to count with (nothing is guessed), or when every goal is met on its day."""
    stored = read_version(repo, owner, *RECORD, None)
    plan = GoalPlan.model_validate(stored.payload) if stored else GoalPlan()
    if not plan.goals:
        return None
    monthly = plan.monthly
    if monthly is None:
        cashflow = read_version(repo, owner, *CASHFLOW, None)
        average = average_savings(cashflow.payload if cashflow else None, today)
        if average is None:
            return None
        monthly = Decimal(average["amount"])
    loans = book.loans if book and plan.loans_apart else ()
    out = timeline(today, start=plan.available, monthly=monthly, goals=plan.goals, loan_payments=payments_by_month(loans, today))
    short = [r for r in out["rows"] if r["short"] >= 1]  # under one đồng is what dividing left
    if not short:
        return None
    first, more = short[0], len(short) - 1
    text = f"Mục tiêu lớn: {first['name']} cần tiền vào {first['due']:%m/%Y}, thiếu {vnd(format(first['short'], 'f'))}"
    text += f"; {more} mục tiêu sau đó cũng thiếu. " if more else ". "
    if out["needed"] is None:
        text += "Tiền có sẵn chưa đủ cho mục tiêu đến hạn ngay tháng này, để dành thêm mỗi tháng không kịp."
    else:
        needed = out["needed"].quantize(Decimal(1), ROUND_CEILING)
        text += f"Để đủ mọi mục tiêu đúng hạn cần dư {vnd(format(needed, 'f'))} mỗi tháng, đang tính {vnd(format(monthly, 'f'))}."
    unread = [x.name for x in loans if loan_payment(x) is None]
    return text + (f" Chưa trừ khoản trả của {', '.join(unread)} vì thiếu dư nợ, lãi hoặc số tháng còn lại." if unread else "")
