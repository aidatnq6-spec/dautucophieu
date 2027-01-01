from datetime import date, timedelta

from investment_agent.domain.deep_stocks import buy_days, deep_stocks, ticker_fall


def days(n):
    return [(date(2014, 1, 1) + timedelta(days=i)).isoformat() for i in range(n)]


def test_bought_once_when_the_index_is_15_percent_under_its_high_and_again_only_after_it_came_back():
    level = [100.0] * 250 + [85.0] * 30 + [93.0, 84.0, 96.0, 84.0]
    once, spread = buy_days(level)
    assert once == [250, 283]  # 93 is not back within 5% of 100, 96 is
    assert spread == [250, 270]  # 281 and 283 come less than 20 sessions after


def test_the_first_year_has_no_full_high():
    assert buy_days([100.0] * 10 + [80.0] * 200) == ([], [])


def board(n=560, **closes):
    d = days(n)
    level = [100.0] * 250 + [84.0] * 5 + [97.0] * (n - 255)
    return d, deep_stocks(list(zip(d, level)), {s: dict(zip(d, c)) for s, c in closes.items()}, min_tickers=3)


def path(at, low, end, n=560):
    """10 for 250 sessions, `at` on the day of buying, `low` once, then `end`."""
    return [10.0] * 250 + [at, low] + [end] * (n - 252)


def test_each_group_has_its_result_after_250_sessions_and_its_worst_loss_on_the_way():
    d, out = board(A=path(9.0, 9.0, 18.0), B=path(6.0, 4.0, 6.6), C=path(5.0, 3.0, 4.0), D=path(4.0, 4.0, 4.0))
    once = {g["group"]: g for g in out["once"]["groups"]}
    assert once["under30"] == {"group": "under30", "buys": 1, "median": 1.0, "up50": 1.0, "loss30": 0.0}
    assert once["from30"] == {"group": "from30", "buys": 1, "median": 0.1, "up50": 0.0, "loss30": 1.0}
    assert once["from50"] == {"group": "from50", "buys": 2, "median": -0.1, "up50": 0.0, "loss30": 0.5}
    assert [(f["date"], f["index"]) for f in out["falls"]] == [(d[250], -0.16)] and out["falls"][0]["groups"] == out["once"]["groups"]
    assert out["spread"]["days"] == 1 and out["deeper_loses_more"] is False  # 0%, 100%, 50%


def test_the_deeper_group_must_lose_more_often_in_both_ways():
    _, out = board(A=path(9.0, 9.0, 18.0), B=path(6.0, 4.0, 6.6), B2=path(6.0, 6.0, 6.6), C=path(5.0, 3.0, 4.0))
    assert out["deeper_loses_more"] is True


def test_a_buy_without_250_sessions_after_it_is_waiting_and_an_empty_floor_says_nothing():
    rows = {s: path(6.0, 6.0, 6.0, 300) for s in "ABC"}
    d, out = board(300, **rows)
    assert out["falls"] == [] and out["waiting"] == [d[250]] and out["deeper_loses_more"] is None
    assert deep_stocks([], {}, min_tickers=3) is None


def test_a_ticker_says_its_fall_and_the_risk_only_while_the_index_is_deep_too():
    d = days(260)
    closes = dict(zip(d, [10.0] * 259 + [6.5]))
    groups = [{"group": "from30", "buys": 738, "loss30": 0.28}]
    deep = ticker_fall(list(zip(d, [100.0] * 259 + [82.0])), closes, groups)
    assert deep == {"date": d[259], "fall": -0.35, "group": "from30", "index": -0.18, "loss30": 0.28, "buys": 738}
    calm = ticker_fall(list(zip(d, [100.0] * 260)), closes, groups)
    assert calm["fall"] == -0.35 and calm["loss30"] is None and calm["buys"] is None
    assert ticker_fall(list(zip(d, [100.0] * 260)), dict(zip(d[100:], [1.0] * 160)), groups) is None  # under 200 sessions
