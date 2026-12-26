"""Từng mã so với gửi tiết kiệm (spec 2026-12-26 WI buổi 3, mục 2). Made-up figures; 365 days apart so a year's rate reads straight."""

from datetime import date
from decimal import Decimal

from investment_agent.domain.ledger import parse_events
from investment_agent.domain.return_hurdle import return_hurdle

D = Decimal
TODAY = date(2026, 12, 26)
YEAR_AGO, TWO_YEARS = "2025-12-26", "2024-12-26"


def ev(n, type_, on, **k):
    return {"event_id": f"e{n}", "type": type_, "effective_at": on, "sequence": n, **k}


def buy(n, on, qty=100, price="10000", s="AAA"):
    return ev(n, "buy", on, security_id=s, quantity=qty, price=price, fee="0", tax="0")


def sell(n, on, qty, price, s="AAA"):
    return ev(n, "sell", on, security_id=s, quantity=qty, price=price, fee="0", tax="0")


def run(rows, values, rate="5", premium="5"):
    return return_hurdle(parse_events([ev(0, "deposit", "2024-01-02", amount="1000000000"), *rows]), values={k: D(v) if v else None for k, v in values.items()},
                         rate=D(rate) if rate else None, premium=D(premium) if premium else None, today=TODAY)


def test_the_same_money_on_the_same_days_at_the_deposit_rate_and_with_the_premium():
    row = run([buy(1, YEAR_AGO)], {"AAA": "1080000"})["rows"][0]
    assert (row["since"], row["days"], row["put_in"], row["gain"], row["ratio"]) == (YEAR_AGO, 365, "1000000", "80000", "0.0800")
    assert (row["deposit"], row["needed"], row["status"]) == ("50000", "100000", "between")  # 8%: over the 5% deposit, under the 10% asked for


def test_the_three_outcomes_and_only_the_deposit_without_a_premium():
    status = lambda value, **k: run([buy(1, YEAR_AGO)], {"AAA": value}, **k)["rows"][0]["status"]  # noqa: E731
    assert [status(v) for v in ("1100000", "1050000", "1049999")] == ["above", "between", "below"]
    assert status("1060000", premium=None) == "above" and status("1040000", premium=None) == "below"
    assert run([buy(1, YEAR_AGO)], {"AAA": "1060000"}, premium=None)["rows"][0]["needed"] is None


def test_sales_and_dividends_come_off_from_the_day_the_money_came_back():
    paid = [ev(3, "cash_dividend_entitlement", "2025-12-20", action_id="a", security_id="AAA", record_date="2025-12-21", payment_date=YEAR_AGO, eligible_quantity=50,
               expected_gross="100000", expected_tax="5000"), ev(4, "cash_dividend_payment", YEAR_AGO, action_id="a", received_net="95000", tax_withheld="5000")]
    row = run([buy(1, TWO_YEARS), sell(2, "2025-12-19", 50, "12000"), *paid], {"AAA": "600000"})["rows"][0]
    assert row["gain"] == "295000" and row["ratio"] == "0.2950"  # 600 sold + 95 dividend + 600 held − 1.000 put in
    waiting = run([buy(1, YEAR_AGO), ev(2, "cash_dividend_entitlement", "2026-12-20", action_id="a", security_id="AAA", record_date="2026-12-21", payment_date=None,
                                        eligible_quantity=100, expected_gross="100000", expected_tax="5000")], {"AAA": "1000000"})["rows"][0]
    assert waiting["gain"] == "95000"  # declared, not paid yet: counted as money still to come


def test_only_the_holding_period_running_now_counts():
    row = run([buy(1, TWO_YEARS), sell(2, "2025-01-10", 100, "5000"), buy(3, YEAR_AGO)], {"AAA": "1200000"})["rows"][0]
    assert row["since"] == YEAR_AGO and row["gain"] == "200000"


def test_under_a_year_and_an_opening_balance_show_figures_but_no_verdict():
    assert run([buy(1, "2026-12-01")], {"AAA": "2000000"})["rows"][0]["status"] == "early"
    opening = {"event_id": "o", "type": "opening_balance", "effective_at": TWO_YEARS, "sequence": 0, "cash": "0", "positions": [{"security_id": "BBB", "quantity": 10, "total_cost": "1000000"}]}
    row = return_hurdle(parse_events([opening]), values={"BBB": D(1_500_000)}, rate=D(5), premium=None, today=TODAY)["rows"][0]
    assert row["status"] == "opening" and row["gain"] == "500000" and row["deposit"] == "102500"


def test_a_missing_price_rate_or_an_unsupported_event_is_named():
    assert run([buy(1, YEAR_AGO)], {"AAA": None})["rows"][0]["status"] == "no_price"
    assert run([buy(1, YEAR_AGO)], {"AAA": "1000000"}, rate=None)["rows"][0]["status"] == "no_rate"
    rights = ev(2, "unsupported_action", "2026-06-01", action_id="r", security_id="AAA", kind="rights_issue")
    row = run([buy(1, YEAR_AGO), rights], {"AAA": "1500000"})["rows"][0]
    assert row["status"] == "blocked" and row["gain"] is None


def test_the_worst_against_the_hurdle_comes_first_and_the_verdicts_are_counted():
    out = run([buy(1, YEAR_AGO), buy(2, YEAR_AGO, s="BBB"), buy(3, "2026-12-01", s="CCC")], {"AAA": "1200000", "BBB": "900000", "CCC": "1000000"})
    assert [r["symbol"] for r in out["rows"]] == ["BBB", "AAA", "CCC"] and out["counts"] == {"above": 1, "between": 0, "below": 1}
