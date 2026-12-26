from datetime import date

from investment_agent.domain.buying_ways import _dip_buys, _run, buying_ways

TODAY = date(2010, 1, 15)


def series(values, year=2000):
    return [(date(year + i // 12, i % 12 + 1, 28), float(v)) for i, v in enumerate(values)]


def ways(out):
    return {w["way"]: w for w in out["ways"]}


def test_a_flat_index_and_no_interest_gives_nothing_in_any_way():
    out = buying_ways(series([100] * 60), years=3, drop=10, rate=0, today=TODAY)
    assert out["reason"] is None and out["periods"] == 60 - 11 - 36 and out["with_dip"] == 0
    assert all(w["median"] == "0.0000" and w["lost"] == 0 and w["won"] == out["periods"] for w in out["ways"])


def test_a_rising_index_favours_buying_at_once():
    out = ways(buying_ways(series([100 * 1.01 ** i for i in range(60)]), years=3, drop=10, rate=0, today=TODAY))
    assert out["lump"]["median"] == f"{1.01 ** 36 - 1:.4f}"
    assert float(out["lump"]["median"]) > float(out["monthly"]["median"]) and out["dip"]["median"] == out["monthly"]["median"]  # never fell


def test_waiting_money_earns_the_rate_and_all_of_it_ends_up_invested():
    value, _ = _run([100.0] * 13, [1] * 12, [1.01] * 13)
    assert abs(value - sum(1.01 ** i for i in range(12)) / 12) < 1e-9


def test_a_deep_fall_takes_two_portions_until_the_money_runs_out():
    assert _dip_buys([False, True, True, False, False, False]) == [1, 2, 2, 1, 0, 0]
    assert _dip_buys([True, True, True]) == [2, 1, 0]


def test_the_fall_is_against_the_highest_of_the_last_twelve_months():
    values = [100] * 12 + [80] + [100] * 47
    assert buying_ways(series(values), years=3, drop=20, rate=0, today=TODAY)["with_dip"] == 2  # periods starting in month 12 or 13 still hold it
    assert buying_ways(series(values), years=3, drop=30, rate=0, today=TODAY)["with_dip"] == 0


def test_worst_start_loss_and_lowest_point():
    values = [100] * 12 + [200] + [100] * 47
    lump = ways(buying_ways(series(values), years=3, drop=20, rate=0, today=TODAY))["lump"]
    assert lump["worst"] == "-0.5000" and lump["worst_from"] == "2001-01" and lump["lost"] == 1 and lump["lowest"] == "-0.5000"


def test_the_month_under_way_is_left_out_and_a_missing_month_is_named():
    points = series([100] * 60)
    assert buying_ways(points, years=3, drop=10, rate=0, today=date(2004, 12, 30))["to"] == "2004-11"
    out = buying_ways(points[:20] + points[21:], years=3, drop=10, rate=0, today=TODAY)
    assert out["reason"] == "index_gap" and out["missing"] == "2001-09" and out["ways"] == []


def test_too_short_or_no_history_says_so():
    assert buying_ways(series([100] * 40), years=3, drop=10, rate=0, today=TODAY)["reason"] == "too_short"
    assert buying_ways([], years=3, drop=10, rate=0, today=TODAY)["reason"] == "no_index"


def test_each_years_own_rate_is_used_and_a_period_needing_a_missing_year_is_left_out():
    points = series([100] * 72)  # 01/2000 to 12/2005
    same = buying_ways(points, years=3, drop=10, rate={y: 6.0 for y in range(2000, 2006)}, today=TODAY)
    assert same["ways"] == buying_ways(points, years=3, drop=10, rate=6, today=TODAY)["ways"] and same["left_out"] == 0
    out = buying_ways(points, years=3, drop=10, rate={y: 6.0 for y in range(2000, 2005)}, today=TODAY)
    assert out["left_out"] == 12 and out["periods"] == same["periods"] - 12 and out["last"] == "2001-12"  # that one ends 12/2004
    higher = buying_ways(points, years=3, drop=10, rate={2000: 6.0, 2001: 6.0, 2002: 12.0, 2003: 6.0, 2004: 6.0, 2005: 6.0}, today=TODAY)
    assert float(ways(higher)["monthly"]["median"]) > float(ways(same)["monthly"]["median"])


def test_no_period_with_every_rate_known_says_so():
    out = buying_ways(series([100] * 60), years=3, drop=10, rate={2001: 5.0}, today=TODAY)
    assert out["reason"] == "no_rates" and out["ways"] == [] and out["left_out"] == 13
