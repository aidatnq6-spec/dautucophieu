"""A month's comparison whose base point is more than 45 days back is said, with its length (owner, 21/12/2026): a sparse series
(fuel ceilings stored from 22/10 then 19/11) read −28% "over a month" that was really eight weeks."""

from datetime import date
from decimal import Decimal

from investment_agent.domain.macro_chain import LONG_SPAN_DAYS, _share_move
from investment_agent.domain.value_chain import read_indicator
from investment_agent.market.value_chain_public import _span_note


def pts(*pairs):
    return [(date.fromisoformat(d), Decimal(v)) for d, v in pairs]


SPARSE = pts(("2026-10-22", "25213"), ("2026-11-19", "19100"), ("2026-12-17", "18044"))
DENSE = pts(("2026-11-12", "19845"), ("2026-11-19", "19100"), ("2026-12-17", "18044"))


def test_a_value_chain_reading_says_how_far_back_its_base_is_when_over_45_days():
    assert LONG_SPAN_DAYS == 45
    r = read_indicator("vn_ron95_price", SPARSE, today=date(2026, 12, 21), max_age_days=21)
    assert (r["from"], r["span_days"], r["long_span"], r["direction"]) == ("2026-10-22", 56, True, "down")
    r = read_indicator("vn_ron95_price", DENSE, today=date(2026, 12, 21), max_age_days=21)
    assert (r["from"], r["span_days"], r["long_span"]) == ("2026-11-12", 35, False)


def test_rates_in_points_say_it_too():
    r = read_indicator("vn10y", pts(("2026-09-01", "4.0"), ("2026-12-18", "4.45")), today=date(2026, 12, 21), max_age_days=7)
    assert (r["kind"], r["span_days"], r["long_span"]) == ("points", 108, True)


def test_the_macro_chain_says_it_too():
    n = _share_move("fuel", SPARSE, Decimal("0.02"), pressure_when="up", today=date(2026, 12, 21))
    assert (n["from"], n["span_days"], n["long_span"]) == ("2026-10-22", 56, True)
    n = _share_move("fuel", DENSE, Decimal("0.02"), pressure_when="up", today=date(2026, 12, 21))
    assert n["long_span"] is False


def test_claude_is_told_the_length_of_a_long_comparison():
    assert _span_note({"from": "2026-10-22", "span_days": 56, "long_span": True}) == (
        "so với 2026-10-22, cách 56 ngày: không có số gần mốc 1 tháng hơn")
    assert _span_note({"from": "2026-11-12", "span_days": 35, "long_span": False}) is None
    assert _span_note(None) is None


def test_a_quarterly_series_is_compared_with_the_quarter_before_and_is_not_flagged_owner_21_12_2026():
    """BEA's software investment is quarterly: 91 days back is its own period, not a missing month."""
    quarters = pts(("2026-01-01", "100"), ("2026-04-01", "102"), ("2026-07-01", "104"))
    r = read_indicator("us_software_invest", quarters, today=date(2026, 12, 21), max_age_days=200)
    assert (r["from"], r["span_days"], r["long_span"], r["quarterly"]) == ("2026-04-01", 91, False, True)
    assert _span_note(r) == "số theo quý: so với quý trước (2026-04-01)"
    # a monthly series with two months missing is still flagged, even 91 days back
    gap = pts(("2026-03-01", "100"), ("2026-04-01", "101"), ("2026-07-01", "104"))
    r = read_indicator("us_software_invest", gap, today=date(2026, 12, 21), max_age_days=200)
    assert (r["long_span"], r["quarterly"]) == (True, False)


def test_customs_imports_tell_claude_they_compare_three_months_with_the_same_three_a_year_before():
    """Nhập khẩu dược (owner, 21/12/2026): not a month's move, so the note says what is compared."""
    assert _span_note({"kind": "yoy_3m", "from": "2025-09-30", "date": "2026-11-30"}) == (
        "tổng 3 tháng gần nhất (đến 2026-11-30) so với cùng 3 tháng năm trước (từ 2025-09-30)")
    assert _span_note({"kind": "yoy_3m", "from": None, "date": "2026-11-30"}) is None
