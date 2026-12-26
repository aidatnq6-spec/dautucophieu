from datetime import date

from investment_agent.domain.yield_rule import leans, yield_record, yield_rule


def ends(n, start=(2015, 1)):
    y, m = start
    return [date(y + (m - 1 + i) // 12, (m - 1 + i) % 12 + 1, 28) for i in range(n)]


def test_the_index_a_year_after_each_direction_with_the_separate_spells():
    days = ends(30)
    values = ["3.00"] * 6 + ["3.50"] * 6 + ["3.00"] * 18  # up for six months, then down for six, then flat
    closes = {d: 1000.0 + 10 * i for i, d in enumerate(days)}
    out = yield_record(list(zip(days, values)), closes)
    by = {r["direction"]: r for r in out["rows"]}
    assert (by["up"]["months"], by["down"]["months"], by["flat"]["months"]) == (6, 6, 0)  # flat months have no full year behind them
    assert by["up"]["spells"] == 1 and by["up"]["rose"] == "1.0000" and by["up"]["median"] == "0.1106"
    assert by["flat"]["median"] is None and out["all"]["months"] == 12 and out["from"] == days[6].isoformat()
    assert out["now"] == {"direction": "flat", "date": days[-1].isoformat(), "value": "3.00", "change": "0.00"}


def test_two_runs_of_the_same_direction_are_two_spells():
    days = ends(40)
    values = ["3.00"] * 6 + ["3.50"] * 6 + ["3.50"] * 6 + ["4.00"] * 6 + ["4.00"] * 16
    out = yield_record(list(zip(days, values)), {d: 1000.0 for d in days})
    assert next(r for r in out["rows"] if r["direction"] == "up")["spells"] == 2


def test_a_month_without_the_one_six_before_is_not_counted():
    days = ends(8)
    points = [p for i, p in enumerate(zip(days, ["3.00"] * 8)) if i != 1]
    assert yield_record(points, {})["now"] is None
    assert yield_record([], {}) == {"from": None, "now": None, "rows": [], "all": None}


def test_the_rule_is_supported_only_when_both_spans_lean_its_way():
    up = lambda m, r: {"rows": [{"direction": "up", "median": m, "rose": r}], "all": {"median": "0.0865", "rose": "0.7211"}}  # noqa: E731
    assert leans(up("0.0502", "0.6757")) is True and leans(up("0.0643", "0.7838")) is False and leans(up(None, None)) is None
    assert yield_rule([], {})["supported"] is None and [s["back"] for s in yield_rule([], {})["spans"]] == [6, 3]
