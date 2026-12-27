from datetime import date, timedelta

from investment_agent.domain.lesson_eight import distribution, loud, medium_term, retest_passed, size_thirds, strong_days
from investment_agent.domain.swings import swings


def test_only_a_quiet_retest_that_passes_the_rebound_counts():
    close = [130.0] * 6 + [115.0, 100.0, 112.0, 120.0, 108.0, 98.0, 108.0, 121.0]
    pivots = swings(close)["pivots"]
    assert retest_passed(close, [1000.0] * 9 + [100.0] * 5, pivots) == [13]
    assert retest_passed(close, [1000.0] * 14, pivots) == []
    assert retest_passed([*close[:-1], 97.0], [1000.0] * 9 + [100.0] * 5, pivots) == []


def test_volume_is_set_beside_the_twenty_sessions_before():
    volume = [100.0] * 20 + [200.0, 199.0]
    assert loud(volume, [5, 20, 21]) == [20]


def test_a_strong_day_needs_its_volume_and_is_not_counted_twice_in_a_week():
    close = [100.0] * 20 + [106.0, 112.0, 112.0, 124.0]
    assert strong_days(close, [100.0] * 20 + [200.0, 400.0, 100.0, 900.0]) == [20]   # the last rise is over the limit
    assert strong_days(close, [100.0] * 24) == []


def test_the_second_distribution_candle_within_five_sessions():
    n = 30
    close, high, low, volume = [100.0] * n, [100.5] * n, [99.5] * n, [100.0] * n
    for i in (22, 25):
        high[i], low[i], volume[i] = 104.0, 99.8, 400.0
    assert distribution(high, low, close, volume) == [25]
    volume[25] = 100.0
    assert distribution(high, low, close, volume) == []


def test_the_filter_needs_the_averages_in_order_and_a_rising_month():
    n = 1100
    days = [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(n)]
    close = [100 * 1.0005 ** (i ** 1.1) for i in range(n)]
    up = medium_term(days, close, range(0, n, 20))["month_filter"]
    assert up and all(i >= 199 for i in up)
    assert medium_term(days, close[::-1], range(0, n, 20)).get("month_filter") == []


def test_thirds_are_named_among_the_tickers_of_the_day():
    days = [f"d{i:03}" for i in range(61)]
    stocks = {f"T{k:02}": {"days": days, "value": [float(k)] * 61} for k in range(30)}
    out = size_thirds(stocks, {"T00": {60}})
    assert (out["T00"][60], out["T10"][60], out["T29"][60]) == ("small", "middle", "large") and sorted(out["T00"]) == [60]
    assert size_thirds(dict(list(stocks.items())[:29]), {"T00": {60}}) == {}
