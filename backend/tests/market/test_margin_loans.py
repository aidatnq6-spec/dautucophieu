import json
from datetime import date, timedelta
from decimal import Decimal

from investment_agent.market.margin_loans import deep_falls, margin_loans, parse, read_margin_loans, refresh_margin_loans

DAY = date(2027, 1, 1)


def answer(*rows, total=None):
    return {"data": [{"code": c, "fiscalDate": d, "numericValue": v} for c, d, v in rows], "totalElements": total or len(rows)}


def source(loans, equity):
    return lambda url: loans if "itemCode:700001" in url else equity


LOANS = answer(("A", "2026-06-30", 80.0), ("B", "2026-06-30", 20.0), ("A", "2026-09-30", 100.0), ("B", "2026-09-30", 20.0), ("C", "2026-09-30", 30.0))
EQUITY = answer(("A", "2026-06-30", 100.0), ("B", "2026-06-30", 100.0), ("A", "2026-09-30", 100.0), ("B", "2026-09-30", 100.0))


def test_each_row_compares_only_firms_with_both_figures(tmp_path):
    assert refresh_margin_loans(tmp_path, get=source(LOANS, EQUITY), today=DAY) == {"status": "ok", "quarters": 2, "conflicts": 0}
    index = [(date(2026, 6, 30), Decimal(1000)), (date(2026, 9, 29), Decimal(900))]
    out = margin_loans(read_margin_loans(tmp_path), index)
    new, old = out["rows"]
    assert new == {"quarter": "2026-09-30", "firms": 3, "loans": "150.0", "ratio": "0.6000", "change": "0.2000", "vnindex": "-0.1000"}
    assert old["ratio"] == "0.5000" and old["change"] is None and old["vnindex"] is None
    assert out["record"] is True and out["peak"] == {"quarter": "2026-09-30", "ratio": "0.6000"} and out["waiting"] is None


def test_a_quarter_waits_until_the_firms_in_held_nine_tenths_of_the_loans_before():
    stored = {"loans": {"2026-09-30": {"A": "90", "B": "10"}, "2026-12-31": {"B": "12"}}, "equity": {}}
    out = margin_loans(stored, [])
    assert out["waiting"] == {"quarter": "2026-12-31", "firms": 1} and [r["quarter"] for r in out["rows"]] == ["2026-09-30"]
    assert out["rows"][0]["ratio"] is None and out["peak"] is None
    stored["loans"]["2026-12-31"] = {"A": "95"}
    out = margin_loans(stored, [])
    assert out["waiting"] is None and out["rows"][0]["change"] == "0.0556"


def daily(first, *levels):
    return [(first + timedelta(days=i), Decimal(v)) for i, v in enumerate(levels)]


def test_each_fall_from_15_percent_stands_beside_the_ratio_known_at_its_top():
    rows = [{"quarter": "2021-06-30", "ratio": "1.2000"}, {"quarter": "2021-03-31", "ratio": "1.0000"}]
    index = daily(date(2021, 7, 28), 100, 90, 86, 80, 91, 93, 95, 84, 80, 85)  # the top of 28/07 comes 28 days after quarter 2: not known yet
    assert deep_falls(index, rows) == [
        {"top": "2021-08-03", "low": "2021-08-05", "fall": "-0.1579", "over": False, "known": {"quarter": "2021-06-30", "ratio": "1.2000"}},
        {"top": "2021-07-28", "low": "2021-07-31", "fall": "-0.2000", "over": True, "known": {"quarter": "2021-03-31", "ratio": "1.0000"}}]


def test_a_fall_under_15_percent_or_before_2021_is_not_listed_and_an_unknown_ratio_is_none():
    assert deep_falls(daily(date(2021, 2, 1), 100, 86, 100), []) == [] and deep_falls([], []) == []
    assert deep_falls(daily(date(2020, 3, 1), 100, 60, 61), []) == []
    assert deep_falls(daily(date(2021, 2, 1), 100, 85), [{"quarter": "2021-03-31", "ratio": "1.0000"}])[0]["known"] is None
    assert deep_falls(daily(date(2021, 9, 1), 100, 85), [{"quarter": "2021-06-30", "ratio": None}, {"quarter": "2021-03-31", "ratio": "1.0000"}])[0]["known"]["quarter"] == "2021-03-31"


def test_quarters_before_2021_serve_only_as_the_quarter_before():
    out = margin_loans({"loans": {"2020-12-31": {"A": "50"}, "2021-03-31": {"A": "60"}}, "equity": {}}, [])
    assert [(r["quarter"], r["change"]) for r in out["rows"]] == [("2021-03-31", "0.2000")]
    assert margin_loans({}, []) == {"reason": "no_data", "rows": [], "waiting": None}


def test_a_bad_answer_keeps_what_is_stored_and_the_source_is_read_once_a_day(tmp_path):
    refresh_margin_loans(tmp_path, get=source(LOANS, EQUITY), today=DAY)
    kept = (tmp_path / "margin-loans.json").read_text(encoding="utf-8")
    later = date(2027, 1, 2)
    for bad in (answer(), "x", answer(("A", "2026-09-30", 1.0), total=2)):
        assert refresh_margin_loans(tmp_path, get=source(LOANS, bad), today=later)["status"] == "error"
        assert (tmp_path / "margin-loans.json").read_text(encoding="utf-8") == kept
    assert refresh_margin_loans(tmp_path, get=None, today=DAY) == {"status": "fresh"}


def test_a_firm_given_two_figures_for_a_quarter_has_none_even_if_one_was_stored(tmp_path):
    twice = answer(("A", "2026-09-30", 1.0), ("A", "2026-09-30", 2.0), ("B", "2026-09-30", 5.0), ("B", "2026-09-30", 5.0))
    assert parse(json.dumps(twice)) == ({"2026-09-30": {"B": "5.0"}}, [("2026-09-30", "A")])
    refresh_margin_loans(tmp_path, get=source(LOANS, EQUITY), today=DAY)
    assert refresh_margin_loans(tmp_path, get=source(twice, EQUITY), today=date(2027, 1, 2))["conflicts"] == 1
    stored = read_margin_loans(tmp_path)["loans"]
    assert stored["2026-09-30"] == {"B": "5.0", "C": "30.0"} and len(stored["2026-06-30"]) == 2  # a firm the source drops for a day stays
