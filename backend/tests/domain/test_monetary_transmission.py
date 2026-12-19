"""Lãi suất ngắn–dài và truyền dẫn tiền tệ (MAI buổi 1, bước 4 và 5, owner 19/12/2026): the 10-year bond yield against the overnight and
one-month interbank rates by day, and the direction of M2, interbank rates and OMO; the loosening or tightening label only from the owner's
threshold (one-month interbank ±0.5 point over 20 sessions)."""

from datetime import date, timedelta

from investment_agent.domain.monetary_transmission import rate_spread, transmission

D = [date(2026, 11, 2) + timedelta(days=i) for i in range(30)]


def test_the_spread_is_taken_on_the_days_all_three_rates_share_and_inversion_is_flagged():
    vn10y = [(D[0], "4.4"), (D[1], "4.45"), (D[2], "4.5"), (D[3], "4.5")]
    on = [(D[0], "2.1"), (D[1], "5.0"), (D[3], "3.0")]
    m1 = [(D[0], "4.0"), (D[1], "6.0"), (D[2], "7.0"), (D[3], "7.46")]
    out = rate_spread(vn10y, on, m1)
    assert [r["ngay"] for r in out["ngay"]] == ["2026-11-02", "2026-11-03", "2026-11-05"]  # D[2] has no overnight rate
    first, second, last = out["ngay"]
    assert first == {"ngay": "2026-11-02", "tpcp_10y": "4.4", "qua_dem": "2.1", "mot_thang": "4.0", "chenh_qua_dem": "2.3",
                     "chenh_mot_thang": "0.4", "dao_nguoc_qua_dem": False, "dao_nguoc_mot_thang": False}
    assert second["dao_nguoc_qua_dem"] is True and second["chenh_qua_dem"] == "-0.55"
    assert last["chenh_mot_thang"] == "-2.96" and last["dao_nguoc_mot_thang"] is True and last["dao_nguoc_qua_dem"] is False
    assert out["moi_nhat"] == last
    assert out["so_ngay"] == 3 and out["so_ngay_dao_nguoc_mot_thang"] == 2 and out["so_ngay_dao_nguoc_qua_dem"] == 1
    assert out["dao_nguoc_tu"] == {"mot_thang": "2026-11-03", "qua_dem": None}  # the current inverted run starts on 03/11
    assert out["canh_bao"] == "Lãi suất liên ngân hàng 1 tháng cao hơn lợi suất TPCP 10 năm từ 03/11/2026: đường lãi suất đảo ngược"


def test_no_shared_day_gives_a_reason():
    out = rate_spread([(D[0], "4.4")], [], [(D[0], "4.0")])
    assert out["ngay"] == [] and out["moi_nhat"] is None and out["canh_bao"] is None
    assert out["ly_do"] == "Chưa có ngày nào đủ cả TPCP 10 năm, liên ngân hàng qua đêm và 1 tháng trong kho"


def _rates(start, step, n=25):
    return [(D[i], str(round(start + step * i, 2))) for i in range(n)]


def _session(day, volume, term=7):
    return {"date": day.isoformat(), "rows": [{"kind": "repo", "group": "Mua kỳ hạn", "term_days": term, "members": "1/1", "volume": volume, "rate": "4.5"}],
            "total": volume}


def test_the_label_follows_the_one_month_rate_over_twenty_sessions():
    out = transmission(m2=[], on=_rates(3.0, -0.01), m1=_rates(7.0, 0.03), omo=[], today=D[24])
    one = out["lien_ngan_hang"]["mot_thang"]
    assert one == {"ngay": D[24].isoformat(), "gia_tri": "7.72", "ngay_so_sanh": D[4].isoformat(), "so_sanh": "7.12", "thay_doi": "0.6", "huong": "tang"}
    assert out["lien_ngan_hang"]["qua_dem"]["huong"] == "giam"
    assert out["nhan"] == "thắt chặt" and out["nguong"] == "0.5"
    assert transmission(m2=[], on=[], m1=_rates(7.0, -0.03), omo=[], today=D[24])["nhan"] == "nới lỏng"
    assert transmission(m2=[], on=[], m1=_rates(7.0, 0.01), omo=[], today=D[24])["nhan"] == "trung tính"


def test_too_few_sessions_give_no_label():
    out = transmission(m2=[], on=[], m1=_rates(7.0, 0.1, n=10), omo=[], today=D[9])
    assert out["nhan"] is None and out["lien_ngan_hang"]["mot_thang"]["so_sanh"] is None
    assert out["ly_do_nhan"] == "Cần 21 phiên lãi suất liên ngân hàng 1 tháng, kho có 10"
    assert out["m2"] == {"ly_do": "Chưa có M2 trong kho"}


def _m2(*points):
    return transmission(m2=[(date.fromisoformat(d), v) for d, v in points], on=[], m1=[], omo=[], today=date(2026, 12, 19))["m2"]


def test_m2_is_never_compared_across_the_state_bank_s_change_of_method_in_october_2025():
    # September 2025 (19.981.000) is on the old method: 5,45% would mix the two (owner 19/12/2026)
    out = _m2(("2025-09-30", "19981000"), ("2025-10-31", "18728000"), ("2025-12-31", "19444000"), ("2026-09-30", "21069378"))
    assert out["cung_ky"] is None and out["tang_so_cung_ky"] is None and out["huong"] is None
    assert "phương pháp" in out["ly_do_cung_ky"] and "10/2026" in out["ly_do_cung_ky"]
    assert (out["cuoi_nam"], out["gia_tri_cuoi_nam"], out["tang_so_cuoi_nam"]) == ("2025-12-31", "19444000", "8.36")  # NHNN's own 8,36%


def test_m2_gives_the_year_on_year_change_once_both_months_are_on_the_new_method():
    points = (("2025-10-31", "18728000"), ("2025-11-30", "18938000"), ("2025-12-31", "19444000"), ("2026-10-31", "20600800"), ("2026-11-30", "21210560"))
    october, november = _m2(*points[:4]), _m2(*points)
    assert (october["cung_ky"], october["tang_so_cung_ky"], october["truoc"], october["ly_do_cung_ky"]) == ("18728000", "10", None, None)
    assert (november["tang_so_cung_ky"], november["truoc"], november["huong"]) == ("12", "10", "tang")


def test_m2_says_which_month_is_missing():
    out = _m2(("2026-11-30", "21000000"))
    assert out["ly_do_cung_ky"] == "Chưa có M2 tháng 11/2025 trong kho" and out["cuoi_nam"] is None and out["tang_so_cuoi_nam"] is None


def test_omo_injection_compares_the_last_five_sessions_with_the_five_before_and_net_waits_for_history():
    sessions = [_session(D[i], "100") for i in range(5)] + [_session(D[i], "300") for i in range(5, 10)]
    omo = transmission(m2=[], on=[], m1=[], omo=sessions, today=D[9])["omo"]
    assert omo["bom_5_phien"] == "1500" and omo["bom_5_phien_truoc"] == "500" and omo["huong"] == "tang"
    assert omo["tu_ngay"] == D[5].isoformat() and omo["den_ngay"] == D[9].isoformat()
    assert omo["rong"] is None
    assert omo["ly_do_rong"] == ("Chưa tính được bơm ròng: khoản đáo hạn của các phiên trước 02/11/2026 không có trong kho (kỳ hạn dài nhất 91 ngày, "
                                 "đủ từ 01/02/2027); kho chỉ có các phiên mua kỳ hạn, không có tín phiếu hút về")


def test_net_omo_subtracts_what_matures_in_the_window_once_history_reaches_back_the_longest_term():
    early = date(2026, 8, 1)
    sessions = [_session(early, "50", term=91), _session(D[0] - timedelta(days=7), "200", term=7)] + [_session(D[i], "10") for i in range(5)]
    omo = transmission(m2=[], on=[], m1=[], omo=sessions, today=D[4])["omo"]
    # the 7-day loan of 26/10 matures on 02/11, inside 02/11–06/11; the 91-day loan of 01/08 matured on 31/10, before it
    assert omo["bom_5_phien"] == "50" and omo["dao_han"] == "200" and omo["rong"] == "-150" and "tín phiếu" in omo["ly_do_rong"]
