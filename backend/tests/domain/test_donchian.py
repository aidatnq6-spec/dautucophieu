"""Kênh Donchian 20 tuần (DHE cao cấp, Bài 02, spec 2026-12-28-phan-ky-macd-tuan-design.md)."""

from datetime import date, timedelta

from investment_agent.domain.donchian import PAST, big_body, break_now, channel_now, edges, first_outs, level_for, narrower, size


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


CALM = [(100.0, 105.0, 95.0, 100.5)] * 40   # open, high, low, close: a body of half a point


def days_of(rows):
    return [(date(2026, 1, 1) + timedelta(days=k), *r) for k, r in enumerate(rows)]


def test_a_break_is_the_first_close_past_the_channel_in_twenty_sessions():
    """Sóng Elliott, Bài 14 (spec 2026-12-28-song-elliott-design.md)."""
    up = (101.0, 107.0, 100.0, 106.0)
    lines = lambda rows: edges([r[1] for r in rows], [r[2] for r in rows])  # noqa: E731
    told = lambda rows: first_outs(lines(rows), [r[3] for r in rows])  # noqa: E731
    assert told(CALM) == [] and told([*CALM, up]) == [(40, "up")]
    assert told([*CALM, (101.0, 107.0, 100.0, 105.0)]) == []                                    # at the edge, or a wick over it
    assert told([*CALM, up, (106.0, 109.0, 105.0, 108.0)]) == [(40, "up")]                      # the second day of one break
    assert told([*CALM, up, *[(100.0, 104.0, 96.0, 100.0)] * 19, (106.0, 109.0, 105.0, 108.0)]) == [(40, "up")]
    assert told([*CALM, up, *[(100.0, 104.0, 96.0, 100.0)] * 20, (106.0, 109.0, 105.0, 108.0)]) == [(40, "up"), (61, "up")]
    assert told([*CALM, up, (99.0, 100.0, 93.0, 94.0)]) == [(40, "up"), (41, "down")]           # each way on its own


def test_how_long_an_edge_has_not_moved():
    lines = [None, (9.0, 1.0), (10.0, 1.0), (10.0, 2.0), (10.0, 2.0)]
    assert (level_for(lines, 4, "up"), level_for(lines, 4, "down"), level_for(lines, 1, "up")) == (3, 2, 1)


def test_a_big_body_goes_the_way_of_the_break():
    opens, closes = [100.0] * 20, [101.0] * 20
    big = lambda o, c, way: big_body([*opens, o], [*closes, c], 20, way)  # noqa: E731
    assert big(100.0, 102.0, "up") and not big(100.0, 101.2, "up") and not big(102.0, 100.0, "up") and big(102.0, 100.0, "down")
    assert big_body(opens, closes, 19, "up") is None                                            # fewer than twenty candles before it


def test_the_newest_break_is_told_with_its_candle_its_edge_and_its_way_back():
    up, over, under = (101.0, 107.0, 100.0, 106.0), (106.0, 108.0, 105.0, 106.0), (106.0, 107.0, 101.0, 104.0)
    day = lambda k: (date(2026, 1, 1) + timedelta(days=k)).isoformat()  # noqa: E731
    assert break_now(days_of(CALM)) is None
    assert break_now(days_of([*CALM, up])) == {"way": "up", "on": day(40), "ago": 0, "edge": 105.0, "level": 21, "body": "big", "back": None, "inside": False}
    left = break_now(days_of([*CALM, up, over, under, over]))
    assert (left["ago"], left["back"], left["inside"]) == (3, day(42), False)
    assert break_now(days_of([*CALM, up, under]))["inside"] is True
    assert break_now(days_of([*CALM, up, *[over] * 19]))["ago"] == 19 and break_now(days_of([*CALM, up, *[over] * 20])) is None
    down = break_now(days_of([*CALM, (100.0, 101.0, 93.0, 94.8)]))
    assert (down["way"], down["edge"], down["body"]) == ("down", 95.0, "big")
    assert break_now(days_of(CALM[:5])) is None
