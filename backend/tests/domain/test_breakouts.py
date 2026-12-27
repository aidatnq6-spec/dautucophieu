from investment_agent.domain.breakouts import first_breaks

HIGH = {"kind": "high", "at": 1, "price": 120.0, "known": 2}
LOW = {"kind": "low", "at": 2, "price": 100.0, "known": 3}


def test_a_wick_past_the_high_is_not_a_close_past_it():
    closes, highs = [100, 120, 100, 115, 118, 121, 130], [100, 125, 101, 121, 119, 122, 131]
    assert first_breaks(closes, highs, closes, [HIGH]) == [{"kind": "high", "at": 1, "price": 120.0, "closed": 5, "touched": 3}]


def test_a_low_is_lost_on_a_close_under_it_and_equal_is_not_past():
    closes = [110, 115, 100, 112, 100, 99]
    assert first_breaks(closes, closes, closes, [LOW])[0] | {"kind": 0, "at": 0, "price": 0} == {"kind": 0, "at": 0, "price": 0, "closed": 5, "touched": None}


def test_days_without_a_range_and_levels_too_old_say_nothing():
    closes = [100, 120, 100] + [110] * 10 + [125]
    assert first_breaks(closes, [None] * 14, [None] * 14, [HIGH], reach=5)[0]["closed"] is None
    assert first_breaks(closes, [None] * 14, [None] * 14, [HIGH])[0] == {"kind": "high", "at": 1, "price": 120.0, "closed": 13, "touched": None}
