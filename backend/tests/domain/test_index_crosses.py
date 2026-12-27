from datetime import date, timedelta

import pytest

from investment_agent.domain.index_crosses import index_crosses


def series(level, first=date(2010, 1, 1)):
    return [(first + timedelta(days=i), float(v)) for i, v in enumerate(level)]


LEVEL = [100 + i * 0.5 for i in range(300)] + [250 - i for i in range(1, 151)] + [100 + i for i in range(1, 201)]


def test_each_cross_has_its_day_its_length_and_the_change_until_the_next():
    out = index_crosses(series(LEVEL))
    down, up = out["rows"]
    assert (down["kind"], down["open"], up["kind"], up["open"]) == ("down", False, "up", True)
    days = (date.fromisoformat(up["on"]) - date.fromisoformat(down["on"])).days
    assert down["months"] == round(days / 30.4375, 1) and down["change"] == pytest.approx(up["close"] / down["close"] - 1, abs=1e-4)
    assert down["after"] == pytest.approx(LEVEL[(date.fromisoformat(down["on"]) - date(2010, 1, 1)).days + 250] / down["close"] - 1, abs=1e-4) and up["after"] is None
    assert (out["down"]["count"], out["down"]["done"], out["down"]["known"], out["up"]["done"], out["up"]["median"]) == (1, 1, 1, 0, None)
    assert out["close"] == 300 and out["fast"] > out["slow"]


def test_the_crosses_down_are_counted_in_each_large_fall():
    out = index_crosses(series([100 + i for i in range(-60, 0)] + [100 + i * 0.5 for i in range(300)] + LEVEL[300:]))
    assert [f["downs"] for f in out["falls"]] == [1]


def test_without_a_cross_since_2009_there_is_nothing():
    assert index_crosses(series(range(100, 400))) is None and index_crosses([]) is None
    assert index_crosses(series(LEVEL, date(2006, 1, 1))) is None
