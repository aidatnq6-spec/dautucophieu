"""Đọc biểu đồ cuối tuần (Elliott, Bài 24; spec 2026-12-28-song-elliott-design.md)."""

from datetime import date, datetime, timedelta, timezone

from investment_agent.domain.week_changes import week_changes

VN = timezone(timedelta(hours=7))


def days(levels):
    """Weekdays from a Monday."""
    out, d = [], date(2025, 1, 6)
    for v in levels:
        out.append((d, float(v)))
        d += timedelta(days=3 if d.weekday() == 4 else 1)
    return out


def read(levels, hour=20):
    rows = days(levels)
    return week_changes(rows, datetime(*rows[-1][0].timetuple()[:3], hour, tzinfo=VN))


def test_a_week_is_told_against_the_one_before():
    up = [100 + i for i in range(60)]
    got = read([*up, 158, 156, 150, 142, 140])
    assert (got["week"], got["close"], round(got["change"], 4)) == ("2025-03-31", 140.0, round(140 / 159 - 1, 4))
    assert got["layers"] == ["up", "open"] and got["fell"] == {"floor": 0.1, "top": 159.0, "top_on": "2025-03-28"} and got["back"] is None and got["changed"]


def test_a_deeper_floor_is_told_once_and_the_way_back_when_it_comes():
    base = [100, 100, 100, 100, 100]
    assert read([*base, 89, 88, 88, 88, 88])["fell"]["floor"] == 0.1
    assert read([*base, 89, 88, 88, 88, 88, 87, 88, 88, 88, 88])["fell"] is None                     # the same depth as the week before
    assert read([*base, 89, 88, 88, 88, 88, 87, 79, 88, 88, 88])["fell"]["floor"] == 0.2             # deeper, though it closed the week higher
    got = read([*base, 89, 88, 88, 88, 88, 95, 99, 100, 101, 102])
    assert got["back"] == {"top": 100.0, "top_on": "2025-01-10", "on": "2025-01-22"} and got["fell"] is None
    assert read([*base, 95, 95, 95, 95, 95, 95, 99, 100, 101, 102])["back"] is None                  # never 10% under it


def test_the_old_levels_closed_past_in_that_week_are_told():
    fell = [100, 105, 110, 105, 98, 96, 94, 95, 97, 99, 101, 103, 105, 107, 108]
    high = read([*fell, 109, 111, 112, 112, 113])["high"]
    assert high == {"level": 110.0, "level_on": "2025-01-08", "on": "2025-01-28"}
    assert read([*fell, 109, 111, 112, 112, 113, 114, 115, 115, 115, 115])["high"] is None           # that was the week before
    low = read([*fell, 100, 97, 93, 92, 92])["low"]
    assert low == {"level": 94.0, "level_on": "2025-01-14", "on": "2025-01-29"}


def test_a_running_week_is_left_out_and_one_week_alone_says_nothing():
    rows = [100, 100, 100, 100, 100, 88, 88, 88, 88, 88]
    assert read(rows, hour=10) is None and read(rows[:5]) is None and week_changes([], datetime.now(VN)) is None
    quiet = read([100] * 10)
    assert not quiet["changed"] and quiet["layers"] == [None, None] and quiet["macd"] == [None, None]
