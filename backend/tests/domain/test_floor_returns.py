from datetime import date

from investment_agent.domain.floor_returns import floor_years, growth_between, own_spans, span_returns


def inputs(**over):
    base = {"deposit": {2022: "6.6", 2023: "6.9", 2024: "4.89"}, "gold": {2022: {"sell": "67000000", "buy": "66000000"}, 2023: {"sell": "73700000", "buy": "70015000"}, 2024: {"sell": "84200000", "buy": "82200000"}},
            "dividends": {2023: "2.00", 2024: "0.00"},
            "funds": {"A": {"2022": {"nav": "100"}, "2023": {"nav": "110"}, "2024": {"nav": "121"}}, "B": {"2022": {"nav": "100"}, "2023": {"nav": "106"}},
                      "C": {"2022": {"nav": "100"}, "2023": {"nav": "130"}}},
            "index": [(date(2022, 12, 30), 1000.0), (date(2023, 12, 29), 1100.0), (date(2024, 12, 31), 990.0), (date(2025, 3, 3), 1300.0)], "cpi": {2023: "3.25"}}
    return {**base, **over}


def test_each_layer_earns_from_one_year_end_to_the_next():
    out = floor_years(**inputs(), today=date(2025, 3, 4))
    a, b = out["years"]
    assert (a["year"], a["deposit"], a["gold"], a["stocks"], a["bond"], a["funds"]) == (2023, "0.0660", "0.1000", "0.1220", "0.1000", 3)  # the deposit made at the end of 2022
    assert (b["year"], b["bond"], b["funds"], b["stocks"], b["cpi"]) == (2024, "0.1000", 1, "-0.1000", None) and a["cpi"] == "0.0325"
    assert (a["dividend"], a["gold_keep"]) == ("0.0200", "0.9500")  # 2% of the closing 1.100 on top; sold at the year end, gold brings the lower buying price
    assert out["missing"] == []


def test_a_gap_ends_the_span_and_the_running_year_is_left_out():
    out = floor_years(**inputs(gold={2022: {"sell": "1", "buy": "1"}, 2024: {"sell": "2", "buy": "2"}}), today=date(2025, 3, 4))
    assert out["years"] == [] and out["missing"] == [{"year": 2024, "layers": ["gold"]}]
    out = floor_years(**inputs(deposit={2023: "6.9"}), today=date(2025, 3, 4))
    assert [y["year"] for y in out["years"]] == [2024]
    out = floor_years(**inputs(), today=date(2026, 1, 9))  # 2025 is over and nothing has its figures yet
    assert [y["year"] for y in out["years"]] == [2023, 2024] and out["missing"] == [{"year": 2025, "layers": ["bond", "gold", "stocks"]}]


def test_a_year_without_its_dividends_is_named_not_shown_without_them():
    out = floor_years(**inputs(dividends={2023: "2.00"}), today=date(2025, 3, 4))
    assert [y["year"] for y in out["years"]] == [2023] and out["missing"] == [{"year": 2024, "layers": ["stocks"]}]


def test_the_books_own_return_by_calendar_year():
    p = lambda d, v: {"date": d, "portfolio": v}  # noqa: E731
    out = own_spans([p("2024-10-01", "100.00"), p("2024-12-31", "110.00"), p("2025-12-31", "99.00"), p("2026-03-02", "108.90")], today=date(2026, 3, 2))
    assert out == [{"year": 2026, "from": "2025-12-31", "to": "2026-03-02", "own": "0.1000", "whole": False}, {"year": 2025, "from": "2024-12-31", "to": "2025-12-31", "own": "-0.1000", "whole": True},
                   {"year": 2024, "from": "2024-10-01", "to": "2024-12-31", "own": "0.1000", "whole": False}]
    assert own_spans([p("2026-03-02", "100.00")], today=date(2026, 3, 2)) == [] and own_spans([], today=date(2026, 3, 2)) == []


def test_part_of_a_year_uses_the_prices_of_its_two_days():
    days = dict(gold={"2024-09-28": "80", "2024-12-31": "88"}, funds={"A": {"2024-10-01": "100", "2024-12-30": "102"}, "B": {"2024-12-30": "200"}},
                index={date(2024, 10, 1): 1000.0, date(2024, 12, 31): 1050.0}, deposit={2023: "4.00"})
    out = span_returns(2024, date(2024, 10, 1), date(2024, 12, 31), **days)
    assert out == {"deposit": "0.0098", "bond": "0.0200", "gold": "0.1000", "stocks": "0.0500", "funds": 1, "dividend": None}  # 91 days of 4% a year
    old = span_returns(2024, date(2024, 10, 1), date(2024, 12, 31), **{**days, "gold": {"2024-09-01": "80", "2024-12-31": "88"}, "deposit": {}})
    assert old["gold"] is None and old["deposit"] is None  # a price a month old is not the price of the day


def test_growth_over_a_year_end_is_chained_layer_by_layer():
    days = dict(gold={"2024-12-01": "100", "2024-12-31": "110", "2025-02-01": "121"}, funds={}, index={date(2024, 12, 1): 1000.0, date(2024, 12, 31): 900.0, date(2025, 1, 31): 990.0}, deposit={2023: "5", 2024: "5"})
    out = growth_between(date(2024, 12, 1), date(2025, 2, 1), **days)
    assert out["gold"] == "0.2100" and out["stocks"] == "-0.0100" and out["bond"] is None and out["deposit"] == "0.0083"
