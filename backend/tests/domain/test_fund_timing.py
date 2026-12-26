from datetime import date

from investment_agent.domain.accumulation import Buy, Plan
from investment_agent.domain.fund_timing import fund_timing, money_growth

TODAY = date(2026, 12, 26)
PLAN = Plan(id="p1", name="Quỹ A", asset="fund", day=5, start="2026-01", amount="1000000", fund="DCDS")


def buy(i, on, amount, units, plan="p1"):
    return Buy(id=f"b{i}", plan=plan, on=on, amount=str(amount), quantity=str(units))


def rows(*buys, nav="120", on="2026-12-25", plans=(PLAN,)):
    return fund_timing(plans, buys, {"DCDS": {"nav": nav, "date": on}}, today=TODAY)["rows"]


def test_buying_most_near_the_top_loses_while_the_fund_rises():
    r = rows(buy(1, date(2025, 12, 25), 1_000_000, 10_000), buy(2, date(2026, 6, 25), 9_000_000, 50_000), nav="120")[0]  # paid 100, then 180
    assert r["fund"] == "0.2000" and r["gain"] == "-2800000" and r["ratio"] == "-0.2800"
    assert r["status"] == "trap" and float(r["own"]) < -0.28 and float(r["gap"]) < 0  # half a year only: worse over the whole time
    assert r["paid_first"] == "100.00" and r["average"] == "166.67"


def test_buying_more_when_it_was_low_beats_the_fund():
    r = rows(buy(1, date(2025, 12, 25), 1_000_000, 10_000), buy(2, date(2026, 6, 25), 4_000_000, 50_000))[0]  # paid 100, then 80
    assert r["status"] == "ok" and float(r["own"]) > float(r["fund"]) == 0.2 and float(r["gap"]) > 0


def test_equal_paths_give_equal_figures():
    # The NAV grew at one steady rate, so when the money went in makes no difference.
    assert abs(money_growth([(0, 100.0), (50, 100.0)], 100 * 1.21 + 100 * 1.1, 100) - 0.21) < 1e-9


def test_one_day_of_buying_has_nothing_to_compare():
    r = rows(buy(1, date(2026, 6, 25), 1_000_000, 10_000), buy(2, date(2026, 6, 25), 1_000_000, 10_000))[0]
    assert r["status"] == "one_day" and r["ratio"] == r["fund"] == "0.2000" and r["own"] is None


def test_purchases_after_the_latest_nav_are_counted_apart():
    r = rows(buy(1, date(2026, 6, 25), 1_000_000, 10_000), buy(2, date(2026, 12, 25), 5_000_000, 50_000))[0]
    assert r["later"] == 1 and r["cost"] == "1000000" and r["status"] == "one_day"
    assert rows(buy(1, date(2026, 12, 26), 1_000_000, 10_000))[0]["status"] == "too_new"


def test_a_fund_without_a_nav_a_stale_one_and_a_plan_without_a_code():
    assert fund_timing((PLAN,), (buy(1, date(2026, 6, 25), 1_000_000, 10_000),), {}, today=TODAY)["rows"][0]["status"] == "no_nav"
    assert rows(buy(1, date(2026, 6, 25), 1_000_000, 10_000), on="2026-11-01")[0]["stale"] is True
    gold = Plan(id="g", name="Vàng", asset="gold", day=5, start="2026-01", chi="1")
    bare = Plan(id="p2", name="Quỹ B", asset="fund", day=5, start="2026-01", amount="1000000")
    out = fund_timing((gold, bare), (buy(1, date(2026, 6, 25), 1, 1, "g"), buy(2, date(2026, 6, 25), 1, 1, "p2")), {}, today=TODAY)
    assert out == {"rows": [], "no_code": 1}
