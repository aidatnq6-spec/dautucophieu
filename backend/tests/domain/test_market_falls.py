from datetime import date, timedelta

from investment_agent.domain.market_falls import index_falls, market_falls


def days(n, first=date(2024, 1, 1)):
    return [(first + timedelta(days=i)).isoformat() for i in range(n)]


def test_a_fall_runs_from_its_top_to_its_low_and_ends_15_percent_over_the_low():
    assert index_falls([100, 90, 86, 80, 91, 93, 95, 84, 80, 85]) == [(0, 3, True), (6, 8, False)]
    assert index_falls([100, 86, 100]) == [] and index_falls([]) == []


def board(**more):
    d = days(260)
    level = [100.0] * 250 + [84.0] + [82.0] * 9
    closes = {"A": dict(zip(d, [10.0] * 250 + [9.3] * 10)), "B": dict(zip(d, [10.0] * 250 + [6.0] * 10)), "C": dict(zip(d, [10.0] * 250 + [5.0] * 10)),
              "NEW": dict(zip(d[100:], [10.0] * 150 + [1.0] * 10))}  # 160 sessions on HOSE: not a year's high yet
    return d, market_falls(list(zip(d, level)), closes, min_tickers=3, **more)


def test_today_stands_beside_the_low_of_each_fall_over_tickers_with_200_sessions():
    d, out = board()
    assert out["now"] == {"date": d[259], "index": -0.18, "tickers": 3, "median": -0.4, "from30": 0.6667, "from50": 0.3333, "from70": 0.0}
    assert [(r["date"], r["over"], r["tickers"]) for r in out["lows"]] == [(d[251], False, 3)]
    assert out["waiting"] == 1  # NEW


def test_sessions_near_the_floor_are_counted_by_year():
    d, out = board()
    assert out["floor"]["last"] == {"date": d[259], "floor": 0, "counted": 4}
    assert out["floor"]["most"] == {"date": d[250], "floor": 4, "counted": 4}  # A fell 7%, the three others more
    assert out["floor"]["years"] == [{"year": "2024", "sessions": 1}]


def test_sessions_with_few_tickers_say_nothing():
    d = days(260)
    out = market_falls([(x, 100.0) for x in d], {"A": dict.fromkeys(d, 10.0)}, min_tickers=3)
    assert out is None
    assert market_falls([], {}, min_tickers=3) is None


def test_lows_before_2018_or_with_few_tickers_are_left_out():
    d = days(300, date(2016, 1, 1))
    level = [100.0] * 250 + [80.0] + [100.0] * 49
    out = market_falls(list(zip(d, level)), {s: dict.fromkeys(d, 10.0) for s in "ABC"}, min_tickers=3)
    assert out["lows"] == [] and out["now"]["median"] == 0.0
