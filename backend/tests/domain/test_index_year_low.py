from datetime import date, timedelta

from investment_agent.domain.index_year_low import year_low


def index(levels):
    return [(date(2015, 1, 1) + timedelta(days=i), v) for i, v in enumerate(levels)]


FLAT = [100.0 + i % 2 for i in range(250)]


def test_an_occasion_is_the_first_year_low_after_sixty_sessions_without_one():
    levels = [*FLAT, 90, 89, *[95.0] * 59, 88, *[95.0] * 61, 87, *[95.0 + k / 100 for k in range(300)]]
    out = year_low(index(levels))
    days = [d.isoformat() for d, _ in index(levels)]
    assert [r["date"] for r in out["rows"]] == [days[i] for i in (373, 250)]  # 88 came exactly 60 sessions after 89: the same occasion
    first = out["rows"][-1]
    assert first["off_high"] == -0.1089 and first["further"] == -0.0333 and first["further_after"] == 123 and first["finished"]
    assert first["after60"] == 0.0556 and out["finished"] == 2 and out["deeper"] == 0


def test_an_occasion_still_running_says_so_and_is_counted_only_where_it_has_the_sessions():
    out = year_low(index([*FLAT, 80, 84]))
    assert out["open"] == out["rows"][0]["date"] == out["low"]["date"] and out["above_low"] == 0.05
    row = out["rows"][0]
    assert row["after60"] is None and row["after250"] is None and not row["finished"] and out["finished"] == 0
    assert out["table"][0]["low"] == {"counted": 0, "up": 0, "median": None}


def test_falling_days_are_kept_apart_from_year_lows():
    levels = [*FLAT, 80, *[85.0] * 100]
    t = year_low(index(levels))["table"][0]
    assert t["low"]["counted"] == 1 and t["low"]["median"] == 0.0625
    assert t["falling"]["counted"] > 0 and t["falling"]["median"] == 0.0  # the days at 85, 16% under 101


def test_a_later_price_never_changes_which_days_were_occasions():
    levels = [*FLAT, 90, *[95.0] * 70, 70, *[75.0] * 20]
    whole = [r["date"] for r in year_low(index(levels))["rows"]][::-1]
    for cut in (252, 300, 322):
        assert [r["date"] for r in year_low(index(levels[:cut]))["rows"]][::-1] == whole[:len([d for d in whole if d <= index(levels)[cut - 1][0].isoformat()])]


def test_under_a_year_of_closes_there_is_nothing_to_tell():
    assert year_low(index(FLAT[:249])) is None and year_low([]) is None
    assert year_low(index([100.0 + i for i in range(260)]))["open"] is None  # never at a low
