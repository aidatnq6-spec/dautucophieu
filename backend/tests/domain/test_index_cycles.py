from datetime import date

import pytest

from investment_agent.domain.index_cycles import index_cycles


def line(*points):
    return [(date.fromisoformat(d), v) for d, v in points]


SERIES = line(("2008-01-02", 900), ("2009-02-24", 235), ("2009-10-22", 624), ("2009-12-17", 435), ("2010-05-06", 550), ("2012-01-06", 336), ("2018-04-09", 1204), ("2019-01-02", 890),
              ("2020-03-24", 659), ("2022-01-06", 1528), ("2022-11-15", 912), ("2026-05-18", 1928), ("2026-12-25", 1573))


def test_the_legs_run_from_turn_to_turn_and_the_last_one_is_still_open():
    out = index_cycles(SERIES)
    assert [(r["kind"], r["from"]["date"], r["to"]["date"], r["months"]) for r in out["legs"]][:3] == [
        ("rise", "2009-02-24", "2009-10-22", 8), ("fall", "2009-10-22", "2009-12-17", 2), ("rise", "2009-12-17", "2010-05-06", 5)]
    assert len(out["legs"]) == 8 and out["legs"][-1]["change"] == pytest.approx(912 / 1528 - 1, abs=1e-4)
    assert out["spread"] == {"rise": {"count": 4, "shortest": 5, "longest": 75}, "fall": {"count": 4, "shortest": 2, "longest": 23}}
    assert out["low_gaps"] == [10, 25, 99, 32]


def test_today_is_told_against_the_open_leg_and_the_level_that_would_end_it():
    now = index_cycles(SERIES)["now"]
    assert (now["kind"], now["from"]["date"], now["extreme"]["date"], now["date"]) == ("rise", "2022-11-15", "2026-05-18", "2026-12-25")
    assert now["months"] == 49 and now["off"] == pytest.approx(1573 / 1928 - 1, abs=1e-4) and now["ends_at"] == pytest.approx(1446.0)


def test_an_open_fall_ends_a_quarter_above_its_low():
    now = index_cycles(SERIES + line(("2027-02-01", 1400), ("2027-03-01", 1450)))["now"]
    assert (now["kind"], now["from"]["date"], now["extreme"]["close"], now["ends_at"]) == ("fall", "2026-05-18", 1400, 1750.0)


def test_too_little_history_is_none():
    assert index_cycles([]) is None and index_cycles(line(("2026-01-02", 1000), ("2026-01-05", 1001))) is None
