import pytest

from investment_agent.domain.retest import setups, volume_share
from investment_agent.domain.swings import swings

SHAPE = [130.0, 100.0, 120.0, 98.0, 108.0]   # down 23%, back to 120, tested at 98, known at 108


def run(*after, shape=SHAPE):
    closes = [*shape, *after]
    return [(x["test"]["price"], x["out"], x["how"]) for x in setups(closes, swings(closes)["pivots"])]


def test_a_test_of_the_low_waits_until_a_close_passes_the_rebound_or_loses_the_test():
    assert run() == [(98.0, None, None)]
    assert run(119.0, 121.0) == [(98.0, 6, "passed")]
    assert run(110.0, 97.0) == [(98.0, 6, "lost")]
    assert run(*[110.0] * 119) == [(98.0, 123, "expired")]


def test_a_shallow_fall_or_a_low_far_from_the_first_is_no_test():
    assert run(shape=[120.0, 100.0, 120.0, 98.0, 108.0]) == []        # 17% down
    assert run(shape=[130.0, 100.0, 120.0, 92.0, 102.0]) == []        # 8% under the first low


def test_the_volume_around_the_test_is_set_against_the_first_low():
    volume = [100.0] * 20 + [50.0] * 20
    assert volume_share(volume, 10, 30, 39) == 0.5
    assert volume_share([*volume[:32], 900.0], 10, 30, 31) == 0.5     # what came after is not read
    assert volume_share([None, *volume[1:]], 3, 30, 39) is None
    assert volume_share([0.0] * 40, 10, 30, 39) is None and volume_share(volume, 10, 30, 39) == pytest.approx(0.5)
