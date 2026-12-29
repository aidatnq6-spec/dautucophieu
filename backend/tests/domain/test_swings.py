import pytest

from investment_agent.domain.swings import dip_now, falling, swings

UP = [100, 120, 105, 130, 115, 140]      # higher highs, higher lows
DOWN = [140, 115, 130, 105, 120, 100]


def test_a_turn_is_known_only_once_the_price_has_come_back_by_the_share_asked():
    out = swings([100, 110, 120, 113, 108, 107, 125], 0.10)
    top = next(p for p in out["pivots"] if p["kind"] == "high")
    assert (top["at"], top["price"], top["known"]) == (2, 120, 4)  # 108 is the first close 10% under 120


def test_higher_highs_and_lows_rise_lower_ones_fall():
    assert swings(UP, 0.10)["state"][-1] == "up"
    assert swings(DOWN, 0.10)["state"][-1] == "down"


def test_the_state_is_unknown_until_two_highs_and_two_lows():
    assert swings([100, 120, 105], 0.10)["state"][-1] is None
    assert swings([100] * 50, 0.10) == {"state": [None] * 50, "pivots": []}


def test_the_state_never_changes_when_later_closes_are_added():
    closes = [100, 120, 105, 130, 115, 140, 120, 128, 110, 118, 95, 130, 101, 140]
    whole = swings(closes, 0.10)["state"]
    for n in range(1, len(closes) + 1):
        assert swings(closes[:n], 0.10)["state"] == whole[:n]


@pytest.mark.parametrize("last, state", [(114, "mixed"), (116, "up")])
def test_a_close_under_the_last_low_ends_a_rise_at_once(last, state):
    # after 130 the close falls: under the low of 115 the low is lower, whether or not the turn back up is known
    assert swings([100, 120, 105, 130, 115, 140, last], 0.10)["state"][-1] == state


def test_the_next_price_that_changes_the_state_is_the_nearest_on_each_side():
    from investment_agent.domain.swings import next_changes
    # up: highs 130, 140 and lows 105, 115; at 122 the close under 115 makes a lower low
    closes = [100, 120, 105, 130, 115, 140, 122]
    assert next_changes(closes, 0.10) == {"below": {"price": 115, "state": "mixed"}, "above": None}
    # down: highs 130, 120 and lows 105, 100; the turn up is known at 110 and leaves it down, a close over 120 makes a higher high
    assert next_changes([140, 115, 130, 105, 120, 100], 0.10)["above"] == {"price": 120, "state": "mixed"}


def test_every_level_told_is_where_the_state_really_changes():
    import random

    from investment_agent.domain.swings import next_changes
    rng = random.Random(3)
    for _ in range(60):
        closes = [100.0]
        for _ in range(120):
            closes.append(round(closes[-1] * (1 + rng.uniform(-0.06, 0.06)), 2))
        now = swings(closes)["state"][-1]
        if now is None:  # too few turns to have a state: no level is told
            continue
        for side, far in (("above", 1), ("below", -1)):
            got = next_changes(closes)[side]
            steps = [closes[-1] * (1 + far * k / 400) for k in range(1, 130)]
            first = next((p for p in steps if swings([*closes, p])["state"][-1] != now), None)
            if first is None:
                assert got is None or abs(got["price"] / closes[-1] - 1) > 0.32
            else:
                assert got and abs(got["price"] / first - 1) < 0.005


def test_no_state_no_level():
    from investment_agent.domain.swings import next_changes
    assert next_changes([], 0.10) == next_changes([100, 101], 0.10) == {"below": None, "above": None}


DIP = [110.0, 100.0, 150.0, 130.0, 144.0]      # 100 to 150, back to 130: 40% given back, known at 144 (4,2% under the high)


def test_the_dip_now_is_the_last_known_low_under_a_high_no_close_has_passed_since():
    now = dip_now(DIP)
    assert (now["start"]["price"], now["top"]["price"], now["low"]["price"], round(now["given"], 3)) == (100.0, 150.0, 130.0, 0.4)
    assert (round(now["gap_known"], 4), round(now["gap"], 4), now["sessions"]) == (0.0417, 0.0417, 0)
    later = dip_now([*DIP, 146.0, 150.0])                                    # a close at the high is not over it
    assert (round(later["gap_known"], 4), later["gap"], later["sessions"]) == (0.0417, 0.0, 2)


def test_there_is_no_dip_once_the_high_is_passed_or_while_its_low_is_not_known_or_when_the_whole_rise_is_given_back():
    assert dip_now([*DIP, 151.0]) is None and dip_now([*DIP, 151.0, 149.0]) is None
    assert dip_now(DIP[:4]) is None and dip_now([*DIP, 129.0]) is None       # falling, its low still to come
    assert dip_now([110.0, 100.0, 150.0, 99.0, 110.0]) is None and dip_now([]) is None and dip_now([150.0, 130.0, 144.0]) is None


RISE = [110.0, 100.0, 115.0, 130.0, 150.0]     # three sessions from 100 to 150


def test_a_fall_under_way_tells_its_depth_and_length_against_the_rise_and_the_close_that_would_make_its_low_known():
    closes = [*RISE, 134.0, 125.0, 128.0]
    now = falling(closes, swings(closes)["pivots"], 7)
    assert (now["start"]["price"], now["top"]["price"], now["low"], now["given"], now["sessions"], now["rose"], now["gone"]) == (100.0, 150.0, 6, 0.5, 3, 3, False)
    assert round(now["confirm"], 6) == 137.5                                  # 10% over the lowest close so far
    assert falling([*closes, 137.5], swings([*closes, 137.5])["pivots"], 8) is None   # known: no longer under way


def test_a_fall_to_the_start_of_the_rise_is_gone_and_a_rise_under_way_is_no_fall():
    closes = [*RISE, 134.0, 100.0]
    assert falling(closes, swings(closes)["pivots"], 6)["gone"] is True
    assert falling(RISE, swings(RISE)["pivots"], 4) is None and falling([], [], -1) is None
    first = [150.0, 130.0]                                                    # a high with no rise known before it
    assert falling(first, swings(first)["pivots"], 1) is None
