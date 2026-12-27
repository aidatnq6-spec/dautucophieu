from datetime import datetime
from decimal import Decimal

import pytest

from investment_agent.domain.buy_check import burst, buy_flags, three_month_change


def closes(*pairs):
    return [(datetime(2026, m, d), float(v)) for m, d, v in pairs]


def test_three_month_change_compares_the_last_close_with_the_close_about_three_months_earlier():
    series = closes((7, 1, 20), (7, 28, 22), (8, 3, 23), (10, 30, 28.6))
    assert three_month_change(series) == {"change": "0.3000", "from": "2026-07-28"}  # last close on or before 30/10 − 92 days
    assert three_month_change(closes((10, 1, 10), (10, 30, 11))) is None             # less than three months stored


def test_flags_name_each_concern_with_its_numbers():
    flags = buy_flags(ticker={"symbol": "KDH", "weight": "0.4100", "over": True}, sector={"sector": "Bất động sản", "weight": "0.4100", "over": True},
                      limit="0.25", pyramid_warnings=[{"short": "gold", "over": ["stocks"]}], stocks_over=True,
                      momentum={"change": "0.3500", "from": "2026-07-28"}, fomo="0.30")
    assert [f["kind"] for f in flags] == ["ticker", "sector", "stocks_layer", "bottom_up", "fomo"]
    assert flags[0] == {"kind": "ticker", "symbol": "KDH", "weight": "0.4100", "limit": "0.25"}
    assert flags[-1] == {"kind": "fomo", "change": "0.3500", "from": "2026-07-28", "threshold": "0.30"}


def test_a_holding_in_loss_is_told_first():
    down = {"loss": "-0.1230", "nth": 2, "thesis": {"state": "none", "label": None, "on": None}}
    flags = buy_flags(ticker=None, sector=None, limit="0.25", pyramid_warnings=[], stocks_over=False, momentum=None, fomo="0.30", down=down)
    assert flags == [{"kind": "average_down", **down}]


def test_nothing_to_flag():
    assert buy_flags(ticker={"symbol": "FPT", "weight": "0.0500", "over": False}, sector=None, limit="0.25", pyramid_warnings=[],
                     stocks_over=False, momentum={"change": "0.1000", "from": "2026-07-28"}, fomo="0.30") == []


def bars(*rows):
    """Twenty quiet sessions at 100 with volume 1000, then the given (high, low, close, volume)."""
    from datetime import date, timedelta
    every = [(100, 100, 100, 1000)] * 20 + list(rows)
    return [(date(2026, 1, 1) + timedelta(days=i), *(Decimal(v) for v in r[:3]), r[3]) for i, r in enumerate(every)]


def test_a_burst_gives_its_half_and_base_and_where_the_price_is_now():
    seen = burst(bars((107, 101, "106.5", 2000), (108, 105, 107, 1500)))
    assert seen == {"status": "seen", "on": "2026-01-21", "sessions_ago": 1, "change": "0.0650", "volume_ratio": "2.0", "close": "107", "half": "103", "base": "100",
                    "last": "107", "last_on": "2026-01-22", "place": "above"}  # the base is the close before when the candle opened with a gap


@pytest.mark.parametrize("last, place", [(105, "upper"), (102, "lower"), (99, "under")])
def test_where_the_price_is_against_the_burst_candle(last, place):
    assert burst(bars((107, 101, 107, 2000), (last, last, last, 900)))["place"] == place


@pytest.mark.parametrize("row", [(106, 100, "105.9", 5000), (107, 100, 107, 1999), (120, 100, 120, 9000)])
def test_a_small_rise_a_usual_volume_or_a_jump_past_the_daily_limit_is_no_burst(row):
    assert burst(bars(row)) == {"status": "none"}


def test_only_the_last_15_sessions_count_and_the_newest_burst_is_told():
    assert burst(bars((107, 100, 107, 2000), *[(107, 107, 107, 1000)] * 15)) == {"status": "none"}
    two = burst(bars((107, 100, 107, 2000), *[(107, 107, 107, 1000)] * 5, (114, 107, 114, 3000)))
    assert two["sessions_ago"] == 0 and two["base"] == "107"


def test_too_few_bars_says_missing():
    assert burst(bars()[:20]) == {"status": "missing"} and burst([]) == {"status": "missing"}


def test_a_week_far_above_its_ten_week_average_is_told_from_finished_weeks_only():
    from datetime import datetime, timedelta, timezone

    from investment_agent.domain.buy_check import far_week
    vn = timezone(timedelta(hours=7))
    fridays = [datetime(2026, 10, 2) + timedelta(days=7 * i) for i in range(12)]   # the last is 18/12
    points = [(d, 100.0) for d in fridays[:-1]] + [(fridays[-1], 120.0)]
    now = datetime(2026, 12, 22, 10, tzinfo=vn)
    assert far_week(points, now) == {"on": "2026-12-18", "close": "120.00", "average": "102.00", "away": "0.1765"}
    assert far_week(points + [(datetime(2026, 12, 21), 90.0)], now)["on"] == "2026-12-18"      # the running week is not one yet
    assert far_week(points[:-1] + [(fridays[-1], 110.0)], now) is None
    assert far_week(points[3:], now) is None and far_week([], now) is None                     # nine weeks
    assert far_week(points, now + timedelta(days=14)) is None                                  # closes that stopped weeks ago
    flags = buy_flags(ticker=None, sector=None, limit="0.25", pyramid_warnings=[], stocks_over=False, momentum=None, fomo="0.30", far=far_week(points, now))
    assert [f["kind"] for f in flags] == ["far_week"] and flags[0]["away"] == "0.1765"
