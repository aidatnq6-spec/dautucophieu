"""Kênh Donchian 20 tuần (DHE cao cấp, Bài 02, spec 2026-12-28-phan-ky-macd-tuan-design.md)."""

from datetime import date, timedelta

from investment_agent.domain.donchian import PAST, channel_now, edges, narrower, size


def weeks_of(rows):
    return [(5 * k + 4, date(2023, 1, 2) + timedelta(days=7 * k), *r) for k, r in enumerate(rows)]


def test_the_edges_are_the_extremes_of_twenty_weeks_with_the_wicks():
    got = edges([10.0] * 5 + [15.0] + [11.0] * 20, [8.0] * 25 + [7.0])
    assert got[18] is None and got[19] == (15.0, 8.0) and got[24] == (15.0, 8.0) and got[25] == (11.0, 7.0)


def test_a_width_is_ranked_only_against_two_whole_years():
    lines = [(100.0 + k, 100.0) for k in range(PAST + 1)]
    assert narrower(lines, PAST) == 1.0 and narrower(lines, PAST - 1) is None
    assert narrower([None, *lines[1:]], PAST) is None
    assert narrower([(120.0, 100.0)] * PAST + [(110.0, 100.0)], PAST) == 0.0
    assert [size(x) for x in (None, 0.2, 0.21, 0.5)] == [None, "narrow", "usual", "wide"]


def test_the_newest_week_is_told_with_the_channel_it_left():
    wide, calm = [(130.0, 90.0, 110.0)] * 104, [(105.0, 95.0, 100.0)] * 20
    now = channel_now(weeks_of(wide + calm))
    assert (now["upper"], now["middle"], now["lower"], now["width"], now["size"], now["out"], now["out_size"]) == (105.0, 100.0, 95.0, 0.1053, "narrow", None, None)
    assert [len(now["lines"][k]) for k in ("upper", "middle", "lower")] == [105] * 3 and now["lines"]["middle"][-1] == {"t": (date(2023, 1, 2) + timedelta(days=7 * 123)).isoformat(), "p": 100.0}
    left = channel_now(weeks_of(wide + calm + [(109.0, 99.0, 108.0)]))
    assert (left["upper"], left["out"], left["out_size"]) == (109.0, "up", "narrow")
    assert channel_now(weeks_of(wide + calm + [(109.0, 99.0, 105.0)]))["out"] is None   # a wick is no break
    assert channel_now(weeks_of(wide + calm + [(99.0, 90.0, 94.0)]))["out"] == "down"
    short = channel_now(weeks_of(calm))
    assert (short["size"], short["narrower"], short["out"]) == (None, None, None) and channel_now(weeks_of(calm[:19])) is None


def test_a_daily_channel_is_ranked_against_its_own_number_of_sessions():
    wide, calm = [(130.0, 90.0, 110.0)] * 40, [(105.0, 95.0, 100.0)] * 20
    assert channel_now(weeks_of(wide + calm))["size"] is None              # not two years of weeks
    assert channel_now(weeks_of(wide + calm), past=30)["size"] == "narrow"
    left = channel_now(weeks_of(wide + calm + [(109.0, 99.0, 108.0)]), past=30)
    assert (left["out"], left["out_size"]) == ("up", "narrow")
