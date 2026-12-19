"""Tài khóa và phối hợp chính sách (MAI buổi 3, owner 19/12/2026): loose from 10% on both total spending and budget investment, tight when both
fall, neutral between; then the fiscal label beside the monetary one. Made-up figures."""

from investment_agent.domain.fiscal_stance import fiscal_view, policy_mix


def month(chi, dau_tu=None, **more):
    row = {"thu": "2600", "thu_du_toan": "103.7", "thu_cung_ky": "8.1", "chi": "2300.4", "chi_du_toan": "72", "chi_cung_ky": chi}
    return {**row, **({"dau_tu": "900", "dau_tu_ke_hoach": "70.4", "dau_tu_cung_ky": dau_tu, "dau_tu_ke_hoach_nam_truoc": "72.8"} if dau_tu else {}), **more}


def label(chi, dau_tu):
    return fiscal_view({"2026-11-30": month(chi, dau_tu)})["nhan"]


def test_the_label_needs_both_spending_and_investment():
    assert label("10", "10") == "mở rộng" and label("9.9", "20") == "trung tính" and label("20", "9.9") == "trung tính"
    assert label("-0.1", "-3") == "thắt chặt" and label("-5", "0") == "trung tính"


def test_a_quarter_s_last_month_without_investment_keeps_the_latest_full_month_s_label():
    out = fiscal_view({"2026-11-30": month("14", "20"), "2026-12-31": month("3")})
    assert out["thang"] == "2026-12-31" and out["nhan"] == "mở rộng" and out["thang_nhan"] == "2026-11-30"
    assert out["can_doi"] == "299.6"
    only = fiscal_view({"2026-12-31": month("3")})
    assert only["nhan"] is None and only["ly_do_nhan"] == "Chưa có tháng nào có cả mức tăng tổng chi và vốn đầu tư từ ngân sách"
    assert only["giai_ngan"] is None


def test_disbursement_is_set_against_the_same_months_of_the_year_before():
    out = fiscal_view({"2026-11-30": month("14", "20")})
    assert out["giai_ngan"] == {"thang": "2026-11-30", "ke_hoach": "70.4", "nam_truoc": "72.8", "chenh": "-2.4"}
    assert [r["thang"] for r in fiscal_view({f"2026-{m:02d}-28": month("1") for m in range(1, 13)} | {"2025-12-31": month("1")})["cac_thang"]][0] == "2026-01-28"


def test_nothing_stored_says_so():
    assert fiscal_view({}) == {"ly_do": "Chưa có số thu chi ngân sách trong kho"}


def test_the_mix_names_the_cell_and_whether_it_is_the_lesson_s():
    out = policy_mix("thắt chặt", "mở rộng")
    assert out["tien_te"] == "thắt chặt" and out["tai_khoa"] == "mở rộng" and out["o_bai_hoc"] is False and out["ly_do"] is None
    assert "đầu tư công" in out["mo_ta"]
    assert policy_mix("nới lỏng", "mở rộng")["o_bai_hoc"] is True
    none = policy_mix(None, "mở rộng")
    assert none["o_bai_hoc"] is None and none["mo_ta"] is None and none["ly_do"] == "Chưa có nhãn tiền tệ"
    assert policy_mix(None, None)["ly_do"] == "Chưa có nhãn tiền tệ và nhãn tài khóa"
    assert len({policy_mix(m, f)["mo_ta"] for m in ("nới lỏng", "trung tính", "thắt chặt") for f in ("mở rộng", "trung tính", "thắt chặt")}) == 9
