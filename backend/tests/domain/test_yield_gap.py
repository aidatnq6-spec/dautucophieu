from datetime import date

from investment_agent.domain.yield_gap import gap_now, gap_record


def ends(n):
    return [date(2015 + i // 12, i % 12 + 1, 28) for i in range(n)]


def test_todays_gap_with_the_yield_of_that_day_or_just_before():
    pe = {date(2026, 12, 24): 10.0, date(2026, 12, 25): 8.0}
    out = gap_now(pe, [(date(2026, 12, 24), "4.50"), (date(2026, 12, 26), "9")])
    assert (out["date"], out["pe"], out["earnings"], out["yield"], out["yield_date"], out["gap"]) == ("2026-12-25", "8.00", "12.50", "4.50", "2026-12-24", "8.00")
    assert out["middle"] is None and out["wide"] is None  # five years of month ends are not there
    assert gap_now(pe, [(date(2026, 12, 1), "4.50")]) is None and gap_now({}, []) is None  # a yield too old is not that day's


def test_todays_gap_against_the_middle_of_the_last_sixty_month_ends():
    days = ends(61)
    pe = {**{d: 10.0 for d in days}, date(2020, 2, 10): 20.0}
    out = gap_now(pe, [(d, "4") for d in days] + [(date(2020, 2, 10), "4")])
    assert out["middle"] == "6.00" and out["gap"] == "1.00" and out["wide"] is False


def test_the_year_after_by_the_gap_and_by_the_pe_alone():
    days = ends(84)
    # P/E and yield both step in month 60: shares dear but the yield fell further, so the gap is wide
    pe = {d: 10.0 if i < 60 else 12.5 for i, d in enumerate(days)}
    points = [(d, "8" if i < 60 else "2") for i, d in enumerate(days)]
    closes = {d: 1000.0 - 5 * i for i, d in enumerate(days)}
    out = gap_record(pe, points, closes)
    by = {r["id"]: r for r in out["rows"]}
    assert out["from"] == days[59].isoformat() and by["all"]["months"] == 13
    assert by["wide"]["months"] == 13 and by["narrow"]["months"] == 0 and by["narrow"]["median"] is None
    assert by["dear"]["months"] == 12 and by["cheap"]["months"] == 1 and by["dear_wide"]["months"] == 12 and by["dear_wide"]["rose"] == "0.0000"
    assert out["gap_parts"] is None and out["pe_parts"] is not None


def test_a_yardstick_parts_the_months_only_when_both_the_middle_and_the_rises_say_so():
    from investment_agent.domain.yield_gap import parts
    row = lambda m, r: {"median": m, "rose": r}  # noqa: E731
    assert parts(row("0.15", "0.86"), row("-0.02", "0.42")) is True and parts(row("0.05", "0.65"), row("0.06", "0.75")) is False
    assert parts(row("0.15", "0.6"), row("0.1", "0.7")) is False and parts(row(None, None), row("0.1", "0.7")) is None


def test_nothing_from_too_little():
    out = gap_record({}, [], {})
    assert out["from"] is None and all(r["months"] == 0 for r in out["rows"])
