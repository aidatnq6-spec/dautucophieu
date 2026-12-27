from datetime import date, timedelta

from investment_agent.domain.lesson_five import channel_moments, room_moments, turn_moments
from investment_agent.domain.swings import swings


def turn(kind, at, price, known=None):
    return {"kind": kind, "at": at, "price": float(price), "known": known or at + 1}


def test_room_and_nearness_use_only_the_turns_known_by_then():
    pivots = [turn("high", 5, 110, 8), turn("low", 9, 100, 25)]
    c = [105.0] * 20 + [108.0] * 20 + [102.0] * 20
    out = room_moments(c, [v + 1 for v in c], [v - 1 for v in c], pivots, warm=21, grid=1)
    assert out["high_near"] == list(range(21, 40)) and out["low_near"] == list(range(40, 60))
    assert out["room_narrow"][0] == 25   # the low was not known before


def test_candles_near_an_old_high_are_small_or_large_beside_the_twenty_before():
    pivots = [turn("high", 5, 110, 8)]
    c = [100.0] * 40 + [108.0] * 5
    wide = [10.0] * 38 + [1.0] * 7
    out = room_moments(c, [v + w for v, w in zip(c, wide)], c, pivots, warm=21, grid=20)
    assert out["high_small"] == [40] and "high_large" not in out
    wide = [1.0] * 38 + [10.0] * 7
    assert room_moments(c, [v + w for v, w in zip(c, wide)], c, pivots, warm=21, grid=20)["high_large"] == [40]


def test_a_turn_short_of_the_channel_and_a_third_rising_high():
    rising = [turn("low", 0, 100), turn("high", 10, 130), turn("low", 20, 110)]
    assert turn_moments([*rising, turn("high", 30, 125, 33)])["short_high"] == [33]   # the far side is at 140 there, the near one at 115
    assert "short_high" not in turn_moments([*rising, turn("high", 30, 139)])
    falling = [turn("high", 0, 130), turn("low", 10, 100), turn("high", 20, 120)]
    assert turn_moments([*falling, turn("low", 30, 108, 34)])["short_low"] == [34]
    legs = [*rising, turn("high", 30, 140), turn("low", 40, 120), turn("high", 50, 150, 55), turn("low", 60, 130), turn("high", 70, 160)]
    assert turn_moments(legs)["third_leg"] == [55]


def test_leaving_a_weekly_channel_over_then_under_the_key_level():
    price, c = 100.0, []
    for i in range(128):   # rising weeks with pullbacks, then a slow fall through the channel and the last low
        price += 3 + i // 16 if i % 16 < 12 else -6
        c.append(price)
    c += [c[-1] - 4 * k for k in range(1, 40)]
    days = [(date(2020, 1, 6) + timedelta(weeks=i)).isoformat() for i in range(len(c))]
    out = channel_moments(days, c, [v + 2 for v in c], [v - 2 for v in c])
    held, lost = out["key_held"][-1], out["key_lost"][-1]
    assert held < lost and len(c) - 1 > lost
    cut = channel_moments(days[:held + 2], c[:held + 2], [v + 2 for v in c[:held + 2]], [v - 2 for v in c[:held + 2]])
    assert cut["key_held"][-1] == held   # nothing after the week was needed to tell it


def test_the_turns_come_from_the_same_reading_as_the_chart():
    assert turn_moments(swings([100, 100, 100])["pivots"]) == {}
