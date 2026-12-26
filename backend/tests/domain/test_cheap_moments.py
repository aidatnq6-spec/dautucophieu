from datetime import date, timedelta
from decimal import Decimal as D

from investment_agent.domain.cheap_moments import deep_falls, profit_change, shift, under_the_low

DAY = date(2020, 1, 1)


def line(*values):
    return [(DAY + timedelta(days=i), D(v)) for i, v in enumerate(values)]


def test_a_fall_counts_from_20_percent_and_ends_within_10_percent_of_the_high():
    falls = deep_falls(line(100, 85, 79, 70, 85, 91, 75, 78))
    assert [(f["date"].day, f["close"], f["high"], f["open"]) for f in falls] == [(4, 70, 100, False), (7, 75, 100, True)]
    assert deep_falls(line(100, 81)) == []


def test_the_high_is_the_past_years_only():
    old = [(DAY, D(200)), (DAY + timedelta(days=300), D(110)), (DAY + timedelta(days=400), D(100))]
    assert [f["date"] for f in deep_falls(old)] == [DAY + timedelta(days=300)]  # the 200 has left the window, 100 is within 10% of 110


def quarters(first, second, third=None):
    names = [shift("2021-Q4", i) for i in range(1, 13)]
    values = [first] * 4 + [second] * 4 + ([third] * 4 if third is not None else [])
    return {n: {"npat_parent": str(v)} for n, v in zip(names, values)}


def test_shift_crosses_years():
    assert shift("2022-Q3", 4) == "2023-Q3" and shift("2022-Q1", -1) == "2021-Q4"


def test_profit_change_adds_only_tickers_with_all_eight_quarters():
    data = {"AAA": quarters(10, 12), "VIC": quarters(10, 40), "NEW": {"2023-Q4": {"npat_parent": "999"}}}
    assert profit_change(data, "2023-Q4") == {"change": "1.6000", "tickers": 2, "up": 2}
    assert profit_change(data, "2023-Q4", skip=frozenset({"VIC"})) == {"change": "0.2000", "tickers": 1, "up": 1}
    assert profit_change(data, "2024-Q4") is None and profit_change({"AAA": quarters(-1, 5)}, "2023-Q4") is None


def test_tickers_under_that_years_low_and_earning_more():
    then, now = date(2022, 11, 15), date(2026, 12, 25)
    p = lambda low, last, day=now: [(date(2022, 1, 5), D(50)), (then, D(low)), (day, D(last))]  # noqa: E731
    out = under_the_low({"AAA": p(20, 18), "BBB": p(20, 15), "CCC": p(20, 30), "OLD": p(20, 1, date(2026, 11, 1)), "NEW": [(now, D(5))]},
                        {"AAA": quarters(10, 12), "BBB": quarters(10, 5)}, year=2022, then="2022-Q4", now="2023-Q4")
    assert (out["compared"], out["under"]) == (3, 2) and [r["symbol"] for r in out["rows"]] == ["AAA"]
    assert out["rows"][0]["gap"] == "-0.1000" and out["rows"][0]["profit_change"] == "0.2000"
