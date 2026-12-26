from datetime import date
from decimal import Decimal as D

from investment_agent.domain.index_without import PERIODS, index_without, start_day

START, END = date(2025, 12, 31), date(2026, 12, 18)


def t(cap, a, b):
    return {"cap": D(cap) if cap else None, "prices": [(START, D(a)), (END, D(b))]}


def test_the_period_starts_at_a_quarters_end():
    assert [start_day(END, p) for p in PERIODS] == [date(2026, 9, 30), date(2026, 6, 30), START, date(2024, 12, 31)]
    assert [start_day(date(2027, 1, 14), p) for p in PERIODS] == [date(2026, 12, 31), date(2026, 9, 30), date(2026, 12, 31), START]


def test_each_change_weighs_by_the_size_at_the_start():
    out = index_without({"VIC": t(100, 10, 14), "AAA": t(200, 10, 8), "BBB": t(100, 10, 9), "NEW": {"cap": None, "prices": [(END, D(5))]}}, start=START, end=END)
    assert out["all"] == {"tickers": 3, "change": "-0.0250", "median": "-0.1000", "up": 1, "down": 2}
    assert out["without"]["change"] == "-0.1667" and out["left_out"] == 1
    assert [r["symbol"] for r in out["pulled_up"]] == ["VIC"] and [r["symbol"] for r in out["pulled_down"]] == ["AAA", "BBB"]
    assert out["pulled_down"][0]["points"] == "-0.1000" and out["vin"][0]["weight"] == "0.2500"


def test_size_groups_are_ranked_at_the_start():
    out = index_without({f"T{i:03}": t(1000 - i, 10, 11 if i < 30 else 9) for i in range(101)}, start=START, end=END)
    assert [(g["group"], g["tickers"], g["change"]) for g in out["groups"]] == [("top30", 30, "0.1000"), ("next70", 70, "-0.1000"), ("rest", 1, "-0.1000")]


def test_a_price_older_than_a_month_is_no_price():
    old = {"cap": D(1), "prices": [(date(2025, 11, 1), D(10)), (END, D(9))]}
    assert index_without({"OLD": old}, start=START, end=END) == {"all": None, "without": None, "vin": [], "groups": [], "pulled_up": [], "pulled_down": [], "left_out": 1}
