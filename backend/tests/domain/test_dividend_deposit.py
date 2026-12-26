from datetime import date
from decimal import Decimal

from investment_agent.domain.dividend_deposit import dividend_row, ranked

TODAY = date(2026, 12, 26)


def row(dividends, issues=(), price="50000", since=2022):
    record = {"dividends": [{"date": d, "cash": c} for d, c in dividends], "share_issues": list(issues)}
    return dividend_row("AAA", record, price=Decimal(price) if price else None, tax=Decimal("0.05"), deposit=Decimal("0.0564"), today=TODAY, since_year=since)


def test_the_last_twelve_months_after_tax_against_a_year_s_deposit():
    out = row([("2026-02-26", "3000"), ("2026-06-01", "1000"), ("2025-12-26", "9999"), ("2024-03-01", "500")])
    assert (out["cash"], out["yield"], out["net"], out["over"]) == ("4000", "0.0800", "0.0760", "0.0196")
    assert (out["years"], out["of"]) == (2, 4)  # 2024 and 2025 of 2022–2025: the list begins in 2022


def test_a_bonus_issue_after_the_payment_thins_it():
    bonus = {"date": "2026-08-01", "kind": "bonus", "ratio": "1"}
    assert row([("2026-06-01", "4000")], [bonus])["yield"] == "0.0400"
    assert row([("2026-09-01", "4000")], [bonus])["yield"] == "0.0800"
    out = row([("2026-06-01", "4000")], [{**bonus, "ratio": None}])
    assert out["reason"] == "unknown_issue" and out["net"] is None


def test_no_price_is_said_and_goes_last():
    none = row([("2026-06-01", "4000")], price=None)
    assert none["reason"] == "no_price" and none["over"] is None
    assert [r["net"] for r in ranked([none, row([]), row([("2026-06-01", "4000")])])] == ["0.0760", "0.0000", None]
