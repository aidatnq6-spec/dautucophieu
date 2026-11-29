"""Sổ cam kết và nợ tiềm tàng (owner, 29/11/2026): what the owner copies from the indirect notes each year, and what follows from it
alone. The lesson's figures: Vingroup 2021, note 39, tỷ đồng."""

import pytest

from investment_agent.domain.commitment_book import CommitmentError, review, validate_year

VIC = {"capital": "28396", "capital_prior": "24773", "lease_pay_lt1": "724", "lease_pay_1to5": "3347", "lease_pay_gt5": "15873",
       "lease_pay_total": "19944", "lease_recv_lt1": "4800", "lease_recv_1to5": "8799", "lease_recv_gt5": "7060", "lease_recv_total": "20659"}


def test_the_lesson_s_year_is_kept_and_its_lease_balance_and_commitment_change_follow():
    entry = validate_year("BCTC hợp nhất 2021, thuyết minh 39", VIC, [{"text": "Bồi thường nhà cung cấp khi dừng xe xăng", "amount": None}])
    y = review({"2021": entry}, revenue={})["years"][0]
    assert y["year"] == "2021" and y["lease_pay"]["total"] == "19944" and y["lease_recv"]["total"] == "20659"
    assert y["lease_gap"] == {"lt1": "4076", "1to5": "5452", "gt5": "-8813", "total": "715"}
    assert y["capital_change"] == {"pct": "0.1462", "against": "đầu năm (cùng thuyết minh)", "before": "24773"}
    assert y["contingent"] == [{"text": "Bồi thường nhà cung cấp khi dừng xe xăng", "amount": None}]


def test_parts_that_do_not_add_up_to_the_total_typed_are_refused():
    with pytest.raises(CommitmentError) as e:
        validate_year("BCTC 2021", {**VIC, "lease_pay_total": "21944"}, [])
    assert e.value.code == "lease_not_total"
    assert e.value.message == "Tiền thuê phải trả: dưới 1 năm + 1–5 năm + trên 5 năm = 19.944 tỷ, khác tổng 21.944 tỷ đã nhập."
    assert validate_year("BCTC 2021", {**VIC, "lease_pay_total": "19945"}, [])["lease_pay_total"] == "19945"  # rounding within 1 tỷ


def test_a_total_is_added_from_three_parts_when_none_is_typed_and_left_empty_when_a_part_is_missing():
    parts = {"lease_pay_lt1": "724", "lease_pay_1to5": "3347", "lease_pay_gt5": "15873", "lease_recv_lt1": "4800"}
    y = review({"2021": validate_year("BCTC 2021", parts, [])}, revenue={})["years"][0]
    assert y["lease_pay"]["total"] == "19944" and y["lease_recv"]["total"] is None
    assert y["lease_gap"] == {"lt1": "4076", "1to5": None, "gt5": None, "total": None}


def test_the_commitment_change_falls_back_to_the_year_entered_before_and_related_sales_go_over_revenue():
    years = {"2020": validate_year("BCTC 2020", {"capital": "24773"}, []),
             "2021": validate_year("BCTC 2021", {"capital": "28396", "related_sales": "1500", "related_purchases": "300"}, [])}
    out = review(years, revenue={"2021": "125306"})["years"]
    assert [y["year"] for y in out] == ["2021", "2020"]
    assert out[0]["capital_change"] == {"pct": "0.1462", "against": "năm 2020 đã nhập", "before": "24773"} and out[1]["capital_change"] is None
    assert out[0]["related_sales_share"] == {"pct": "0.0120", "revenue": "125306"}
    assert out[1]["related_sales_share"] is None and out[0]["related_purchases"] == "300"


def test_related_sales_without_the_year_s_revenue_say_why():
    y = review({"2021": validate_year("BCTC 2021", {"related_sales": "1500"}, [])}, revenue={})["years"][0]
    assert y["related_sales_share"] == {"pct": None, "revenue": None, "reason": "Chưa có doanh thu thuần năm 2021 trong báo cáo VNDirect đã lưu"}


@pytest.mark.parametrize("source, fields, contingent, code", [
    (" ", VIC, [], "invalid_source"),
    ("BCTC", {}, [], "nothing_entered"),
    ("BCTC", {"capital": "-5"}, [], "invalid_amount"),
    ("BCTC", {"capital": "abc"}, [], "invalid_amount"),
    ("BCTC", {"unknown": "5"}, [], "invalid_field"),
    ("BCTC", {}, [{"text": " ", "amount": "5"}], "invalid_contingent"),
    ("BCTC", {}, [{"text": "x", "amount": None}] * 11, "too_many_contingent"),
])
def test_a_year_needs_a_source_a_figure_and_plain_amounts(source, fields, contingent, code):
    with pytest.raises(CommitmentError) as e:
        validate_year(source, fields, contingent)
    assert e.value.code == code
