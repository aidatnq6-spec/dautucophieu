"""Độ trễ khi xác nhận đỉnh, đáy VN-Index (DHE Bài 09, spec 2026-12-27-do-tre-xac-nhan-design.md)."""

from datetime import date, datetime, timedelta, timezone

from investment_agent.domain.index_delay import WAYS, _changes, _told, index_delay

VN = timezone(timedelta(hours=7))


def series(level):
    out, d = [], date(2009, 1, 5)
    for v in level:
        out.append((d, float(v)))
        d += timedelta(days=3 if d.weekday() == 4 else 1)
    return out


LEVEL = [200 + i for i in range(260)] + [460 - i for i in range(1, 201)] + [260 + i for i in range(1, 261)]
NOW = datetime(2030, 1, 1, tzinfo=VN)


def test_each_way_is_told_after_the_turn_with_how_far_the_index_had_gone():
    out = index_delay(series(LEVEL), NOW)
    high, low = [r for r in out["rows"] if r["kind"] == "high"][0], out["rows"][-1]
    assert (high["close"], low["close"], low["next"]) == (459.0, 260.0, None)
    week, month = low["ways"]["week_ma10"], low["ways"]["macd_month"]
    assert week["state"] == "ok" and week["moved"] > 0 and week["left"] is None and week["on"] > low["on"]
    assert high["ways"]["week_ma10"]["moved"] < 0 and high["ways"]["week_ma10"]["left"] < 0
    assert month["state"] in ("ok", "waiting") and set(low["ways"]) == set(WAYS)
    assert low["ways"]["ma50_200"]["months"] > week["months"]
    assert out["ways"]["week_ma10"]["low"]["ok"] >= 1 and out["ways"]["week_ma10"]["changes"] >= 2


def test_a_way_already_there_too_late_or_not_yet_is_named_and_not_dated():
    sides = [(0, "up"), (5, "down"), (9, "up")]
    assert _told(sides, "up", 2, 20) == {"state": "before"} and _told(sides, "up", 6, 8) == {"state": "late"}
    assert _told(sides, "up", 6, 20) == {"state": "ok", "at": 9} and _told(sides[:2], "up", 6, None) == {"state": "waiting"} and _told(sides[:2], "up", 6, 7) == {"state": "late"}
    assert _changes([(0, "up"), (1, None), (2, "up"), (3, "down")], 0) == 1


def test_without_a_large_turn_there_is_nothing():
    assert index_delay(series(range(100, 120)), NOW) is None and index_delay([], NOW) is None
