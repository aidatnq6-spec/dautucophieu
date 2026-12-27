import pytest

from investment_agent.domain.swings import swings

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
