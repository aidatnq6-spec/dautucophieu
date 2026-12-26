"""Thử mốc tự do bằng lịch sử (spec 2026-12-26): every figure here is worked out by hand on made-up months."""

from datetime import date
from decimal import Decimal

from investment_agent.domain.withdrawal_history import month_ends, real_growth, withdrawal_history


def flat(first: int, last: int, value: float = 100.0) -> list:
    return [(date(y, m, 28), value) for y in range(first, last + 1) for m in range(1, 13)]


def cpi(first: int, last: int, value: str = "0") -> list:
    return [{"year": y, "value": value} for y in range(first, last + 1)]


def test_the_last_close_of_each_month_is_kept():
    assert month_ends([(date(2020, 1, 2), 1.0), (date(2020, 1, 31), 2.0), (date(2020, 2, 3), 3.0)]) == {"2020-01": 2.0, "2020-02": 3.0}


def test_real_growth_takes_the_years_inflation_out_of_the_index():
    g = real_growth(flat(2000, 2001), cpi(2000, 2001, "12"))
    assert g["start"] == "2000-12" and g["end"] == "2001-12" and len(g["growth"]) == 12
    product = 1.0
    for x in g["growth"]:
        product *= x
    assert abs(product - 1 / 1.12) < 1e-9


def test_a_missing_month_or_year_is_named_and_nothing_is_computed():
    holes = [p for p in flat(2000, 2003) if p[0] != date(2002, 5, 28)]
    assert real_growth(holes, cpi(2000, 2003)) == {"reason": "index_gap", "missing": "2002-05"}
    assert real_growth(flat(2000, 2003), [c for c in cpi(2000, 2003) if c["year"] != 2002]) == {"reason": "cpi_gap", "missing": "2002"}
    assert real_growth([], cpi(2000, 2003))["reason"] == "no_index" and real_growth(flat(2000, 2003), [])["reason"] == "no_cpi"


def test_money_lasts_one_over_the_rate_when_nothing_grows():
    # No growth, no inflation: 7% a year empties the capital at the 172nd withdrawal (14,3 years); 5% lasts exactly 20 years.
    out = withdrawal_history(flat(2000, 2025), cpi(2000, 2025), spending=Decimal(10_000_000), capital=None)
    rows = {r["rate"]: r for r in out["rows"]}
    assert out["status"] == "ok" and out["starts"] == {"10": 181, "15": 121, "20": 61}
    assert rows["7"]["ran_out"] == {"10": "0.0000", "15": "1.0000", "20": "1.0000"} and rows["7"]["worst"]["years"] == "14.3"
    assert rows["5"]["ran_out"]["20"] == "0.0000" and rows["5"]["worst"] is None
    assert rows["4"]["capital"] == "3000000000"  # 120 tr a year at 4%


def test_the_worst_start_is_the_one_before_the_fall():
    points = [(d, 100.0 if d < date(2003, 6, 1) else 40.0) for d, _ in flat(2000, 2025)]
    worst = withdrawal_history(points, cpi(2000, 2025), spending=Decimal(10_000_000), capital=None)["rows"][-1]["worst"]
    assert worst["from"] == "2000-12" or worst["from"] < "2003-06"
    assert float(worst["years"]) < 14.3


def test_the_owners_capital_adds_a_row_at_its_own_rate():
    out = withdrawal_history(flat(2000, 2025), cpi(2000, 2025), spending=Decimal(10_000_000), capital=Decimal(1_200_000_000))
    assert out["own"]["rate"] == "10.00" and out["own"]["ran_out"]["10"] == "0.0000" and out["own"]["ran_out"]["15"] == "1.0000"
    assert withdrawal_history(flat(2000, 2025), cpi(2000, 2025), spending=Decimal(1), capital=Decimal(0))["own"] is None


def test_too_little_history_for_a_horizon_leaves_it_empty():
    out = withdrawal_history(flat(2000, 2012), cpi(2000, 2012), spending=Decimal(1_000_000), capital=None)
    assert out["starts"]["15"] == 0 and out["rows"][0]["ran_out"]["15"] is None and out["rows"][0]["ran_out"]["10"] is not None
