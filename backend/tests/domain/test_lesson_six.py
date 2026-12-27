from investment_agent.domain.lesson_six import breakout_moments, pace_moments


def turn(kind, at, price, known):
    return {"kind": kind, "at": at, "price": float(price), "known": known}


PIVOTS = [turn("low", 0, 100, 1), turn("high", 10, 150, 12), turn("low", 20, 120, 22), turn("high", 30, 140, 32)]  # the line falls 0,5 a session: 125 at 60


def path(tail):
    return [130.0] * 32 + [122.0] * 10 + tail


def test_the_line_breaks_before_the_inner_high_and_the_thrust_needs_both_frames():
    c = path([134.0, 135.0, 141.0, 142.0])   # the line stands at 134 at 42, 133.5 at 43
    n = len(c)
    out = breakout_moments(c, PIVOTS, ["pos_up"] * n, ["pos_down"] * n)
    assert out == {"first_fall": [22], "break_line": [43], "thrust": [43], "break_high": [44]}
    assert "thrust" not in breakout_moments(c, PIVOTS, ["pos_down"] * n, ["pos_up"] * n)
    assert "thrust" not in breakout_moments(c, PIVOTS, ["pos_up"] * n, ["neg_up"] * n)


def test_no_entry_once_the_rise_is_undone_or_was_small():
    c = path([99.0, 150.0])
    out = breakout_moments(c, PIVOTS, [None] * len(c), [None] * len(c))
    assert out == {"first_fall": [22]}
    small = [turn("low", 0, 130, 1), *PIVOTS[1:]]
    assert breakout_moments(c, small, [None] * len(c), [None] * len(c)) == {}


def test_the_thirds_are_drawn_among_the_tickers_of_the_same_day():
    days = [f"d{i}" for i in range(121)]
    stocks = {f"T{k:02}": {"days": days, "close": [100.0] * 120 + [100.0 + k]} for k in range(30)}
    out = pace_moments(stocks, {d: i for i, d in enumerate(days)}, warm=120, grid=20)
    assert sorted(s for s in out if out[s]["pace_fast"]) == [f"T{k}" for k in range(20, 30)] and out["T00"]["pace_slow"] == [120]
    few = dict(list(stocks.items())[:29])
    assert pace_moments(few, {d: i for i, d in enumerate(days)}, warm=120, grid=20) == {}
