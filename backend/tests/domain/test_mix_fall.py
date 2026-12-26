from datetime import date
from decimal import Decimal

from investment_agent.domain.mix_fall import deepest_fall, index_fall, months_in_years

HALF = {"deposit": Decimal(0), "bond": Decimal(0), "gold": Decimal("0.5"), "stocks": Decimal("0.5"), "crypto": Decimal(0)}
YEARS = [{"year": 2021, "deposit": "0.06", "bond": "0.05", "gold": "0.10", "stocks": "0.30"}]
INDEX = {date(2020, 12, 31): 1000.0, date(2021, 1, 4): 1100.0, date(2021, 1, 29): 1200.0, date(2021, 2, 26): 800.0, date(2021, 12, 31): 1280.0}


def months(**over):
    base = {"deposit": {2020: "6"}, "gold": {"2020-12": "50", "2021-01": "50", "2021-02": "50"}, "funds": {"A": {"2020-12": "10", "2021-01": "10.1"}, "B": {"2021-01": "7"}}, "index": INDEX}
    return months_in_years(YEARS, **{**base, **over})


def test_each_month_is_counted_from_the_year_end_before_and_december_is_the_years_own():
    m = months()
    assert (m["2021-01"]["stocks"], m["2021-01"]["gold"], m["2021-01"]["bond"]) == (Decimal("0.2"), 0, Decimal("0.01"))  # fund B has no price to start from
    assert round(m["2021-06"]["deposit"], 4) == Decimal("0.0296") and m["2021-06"]["stocks"] is None and m["2021-12"]["stocks"] == Decimal("0.30")


def test_a_year_that_closed_up_still_fell_inside():
    out = deepest_fall(HALF, months())
    assert out == {"rate": "-0.1818", "peak": "2021-01", "trough": "2021-02", "back": "2021-12", "missing": 9}  # 1,1 → 0,9 → 1,2


def test_a_layer_not_held_is_not_missed_and_a_mix_that_never_fell_says_nought():
    only = {**dict.fromkeys(HALF, Decimal(0)), "deposit": Decimal("0.6"), "crypto": Decimal("0.4")}
    out = deepest_fall(only, months())
    assert out["rate"] == "0.0000" and out["missing"] == 0
    assert deepest_fall({**dict.fromkeys(HALF, Decimal(0)), "crypto": Decimal(1)}, months()) is None and deepest_fall(HALF, {}) is None


def test_vnindex_by_the_session():
    assert index_fall(INDEX, first=2021, last=2021) == {"rate": "-0.3333", "peak": "2021-01-29", "trough": "2021-02-26"}
    assert index_fall({}, first=2021, last=2021) is None
