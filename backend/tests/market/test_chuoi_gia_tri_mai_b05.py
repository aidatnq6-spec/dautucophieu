"""Chuỗi giá trị theo ba ví dụ Đầu vào – Sản xuất – Đầu ra của bài MAI buổi 5 (owner, 21/12/2026): ngân hàng, bán lẻ, thép."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from investment_agent.domain.value_chain import read_indicator
from investment_agent.market.value_chain_public import _why_missing
from investment_agent.market.value_chains import Source, load_value_chains


def factors(chain_id):
    chain = next(c for c in load_value_chains().chains if c.id == chain_id)
    return {f.id: f for f in chain.factors}


def test_bank_reads_credit_growth_and_the_ten_year_yield_at_its_output():
    f = factors("bank")
    assert (f["credit_growth"].indicator, f["credit_growth"].stage, f["credit_growth"].when_up, f["credit_growth"].weight) == (
        "vn_credit_ytd", "output", "good", "major")
    assert (f["gov_bond_yield"].indicator, f["gov_bond_yield"].stage, f["gov_bond_yield"].when_up, f["gov_bond_yield"].weight) == (
        "vn10y", "output", "bad", "minor")


def test_ict_retail_reads_the_dollar_and_petrol_at_its_input():
    f = factors("ict-retail")
    assert (f["usd_vnd"].indicator, f["usd_vnd"].stage, f["usd_vnd"].when_up, f["usd_vnd"].weight) == ("usd_vnd_vcb", "input", "bad", "major")
    assert (f["petrol"].indicator, f["petrol"].stage, f["petrol"].when_up, f["petrol"].weight) == ("vn_ron95_price", "input", "bad", "small")


def test_steel_reads_the_dollar_at_its_input_and_public_investment_at_its_output():
    f = factors("steel")
    assert (f["usd_vnd"].indicator, f["usd_vnd"].stage, f["usd_vnd"].when_up, f["usd_vnd"].weight) == ("usd_vnd_vcb", "input", "bad", "minor")
    assert (f["public_invest"].indicator, f["public_invest"].stage, f["public_invest"].when_up, f["public_invest"].weight) == (
        "vn_public_invest_yoy", "output", "good", "major")


def test_each_new_factor_cites_the_lesson_which_has_no_web_address():
    config = load_value_chains()
    lesson = config.sources["mai-b05"]
    assert lesson.url is None and "buổi 5" in lesson.title
    for chain_id, ids in (("bank", ("credit_growth", "gov_bond_yield")), ("ict-retail", ("usd_vnd", "petrol")),
                          ("steel", ("usd_vnd", "public_invest"))):
        f = factors(chain_id)
        assert all(any(r.source == "mai-b05" for r in f[i].refs) for i in ids)
    # a web address, when there is one, is still checked
    with pytest.raises(ValidationError):
        Source(title="X", publisher="Y", date="2026-12", url="không phải địa chỉ")


def points(*pairs):
    return [(date.fromisoformat(d), Decimal(v)) for d, v in pairs]


def test_credit_growth_reads_the_year_to_date_figure_against_the_same_month_a_year_before():
    year = points(("2025-10-31", "15.31"), ("2025-11-30", "16.85"), ("2026-09-30", "11.69"), ("2026-10-31", "13.40"))
    r = read_indicator("vn_credit_ytd", year, today=date(2026, 12, 21), max_age_days=100)
    assert (r["direction"], r["change"], r["kind"], r["from"]) == ("down", "-1.91", "ytd_yoy", "2025-10-31")
    up = read_indicator("vn_credit_ytd", points(("2025-10-31", "12.00"), ("2026-10-31", "13.40")), today=date(2026, 12, 21), max_age_days=100)
    assert (up["direction"], up["change"]) == ("up", "1.40")
    flat = read_indicator("vn_credit_ytd", points(("2025-10-31", "13.00"), ("2026-10-31", "13.40")), today=date(2026, 12, 21), max_age_days=100)
    assert flat["direction"] == "flat"


def test_credit_growth_without_the_same_month_a_year_before_has_no_direction():
    r = read_indicator("vn_credit_ytd", points(("2025-10-31", "15.31"), ("2026-08-31", "10.19"), ("2026-09-30", "11.69")),
                       today=date(2026, 12, 21), max_age_days=100)
    assert (r["direction"], r["change"], r["kind"], r["from"]) == (None, None, "ytd_yoy", None)
    assert _why_missing({"reason": "no_prior_year", "max_age_days": 100}) == "chưa có số cùng kỳ năm trước"
