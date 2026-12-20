"""Áp lực tỷ giá (MAI buổi 4, spec 2026-12-20): the balance of payments, the VND–USD rate gap and the label that joins them."""
from datetime import date, timedelta

from investment_agent.domain.fx_pressure import bop_view, fx_pressure, rate_gap

BASE = {"hang_hoa": "0", "dich_vu": "0", "thu_nhap_dau_tu": "0", "chuyen_giao": "0", "von": "0", "truc_tiep": "0", "gian_tiep": "0", "khac": "0",
        "nhap_khau": "160891", "nguon": "IMF"}


def quarter(ca, fa, eo, overall, **extra):
    return {**BASE, "vang_lai": ca, "tai_chinh": fa, "loi_sai_sot": eo, "tong_the": overall, **extra}


QUARTERS = {"2025-Q4": quarter("7654", "7076", "-12375", "2355"), "2026-Q1": quarter("2207", "764", "-4049", "-1078"),
            "2026-Q2": quarter("-11101", "1899", "9283", "81"), "2026-Q3": quarter("908", "2346", "-2809", "445", nguon="NHNN")}
RESERVES = {"2026-07": "84767", "2026-08": "84614"}


def test_each_quarter_gets_the_owners_label_newest_first():
    got = bop_view(QUARTERS, RESERVES)
    assert [(q["ky"], q["nen_tang"], q["tong_the"], q["nhan"]) for q in got["quy"]] == [
        ("2026-Q3", "3.254", "0.445", "thặng dư"), ("2026-Q2", "-9.202", "0.081", "nền tảng yếu"),
        ("2026-Q1", "2.971", "-1.078", "nghi găm giữ, vốn chảy ngầm"), ("2025-Q4", "14.73", "2.355", "thặng dư")]
    assert got["quy"][0]["ten"] == "quý III/2026" and got["quy"][0]["nguon"] == "NHNN"
    assert got["quy"][0]["von_tai_chinh"] == "2.346"


def test_errors_and_omissions_are_set_against_their_usual_size():
    """Negative in 18 of the 19 quarters since 2022, so the sign alone says nothing."""
    eo = bop_view(QUARTERS, RESERVES)["loi_sai_sot"]
    assert eo == {"moi_nhat": "-2.809", "trung_vi_truoc": "-4.049", "so_quy_truoc": 3, "so_quy_am": 3, "so_quy": 4}


def test_the_reserves_are_set_against_the_imports_of_the_last_whole_quarter():
    r = bop_view(QUARTERS, RESERVES)["du_tru"]
    assert (r["thang"], r["ty_usd"], r["doi"], r["thang_nhap_khau"], r["quy_nhap_khau"]) == ("2026-08", "84.614", "-0.153", "1.6", "2026-Q2")
    assert bop_view(QUARTERS, {"2025-11": "80000"})["du_tru"]["thang_nhap_khau"] is None
    assert bop_view(QUARTERS, {})["du_tru"] is None


def test_an_empty_store_says_so():
    assert bop_view({}, {}) == {"ly_do": "Chưa có cán cân thanh toán trong kho"}


DAYS = [date(2026, 11, 2) + timedelta(days=i) for i in range(25)]


def flat(value, days=DAYS):
    return [(d, value) for d in days]


def test_the_one_week_gap_below_zero_on_ten_of_twenty_sessions_is_pressure():
    sofr = flat("4.17")
    week = [(d, "3" if i >= 15 else "5") for i, d in enumerate(DAYS)]
    got = rate_gap(on=flat("2.16"), w1=week, m1=flat("7.46"), sofr=sofr)
    assert (got["nhan"], got["so_phien_am"], got["so_phien"]) == ("áp lực tỷ giá", 10, 20)
    assert [(t["ky_han"], t["chenh"], t["so_phien_am"]) for t in got["cac_ky_han"]] == [("Qua đêm", "-2.01", 20), ("1 tuần", "-1.17", 10), ("1 tháng", "3.29", 0)]
    nine = [(d, "3" if i >= 16 else "5") for i, d in enumerate(DAYS)]
    assert rate_gap(on=[], w1=nine, m1=[], sofr=sofr)["nhan"] == "chưa có áp lực"
    assert rate_gap(on=[], w1=flat("4.17"), m1=[], sofr=sofr)["so_phien_am"] == 0  # equal is not below


def test_a_session_takes_the_last_sofr_up_to_five_days_before_and_never_a_later_one():
    got = rate_gap(on=[], w1=[(date(2026, 12, 1), "4"), (date(2026, 12, 7), "4"), (date(2026, 12, 20), "4")], m1=[],
                   sofr=[(date(2026, 12, 2), "4.1"), (date(2026, 12, 8), "4.2")])
    assert [(p["ngay"], p["sofr"], p["ngay_sofr"]) for p in got["cac_phien"]] == [("2026-12-07", "4.1", "2026-12-02")]
    assert got["nhan"] is None and got["ly_do_nhan"] == "Cần 20 phiên có cả lãi suất 1 tuần và SOFR, kho có 1"
    assert rate_gap(on=[], w1=[], m1=[], sofr=[])["ly_do_nhan"] == "Cần 20 phiên có cả lãi suất 1 tuần và SOFR, kho có 0"


BAND = {"room": "0.0282", "near_ceiling": False, "vcb": {"date": "2026-12-20", "value": "26250"}}
TIGHT = rate_gap(on=[], w1=flat("3"), m1=[], sofr=flat("4.17"))
CALM = rate_gap(on=[], w1=flat("5"), m1=[], sofr=flat("4.17"))


def test_the_leading_signs_say_whether_and_the_balance_says_why():
    weak = bop_view({"2026-Q2": QUARTERS["2026-Q2"]}, {})
    hoard = bop_view({"2026-Q1": QUARTERS["2026-Q1"]}, {})
    surplus = bop_view(QUARTERS, RESERVES)
    assert fx_pressure(TIGHT, BAND, weak)["nhan"] == "áp lực, nền tảng yếu"
    assert fx_pressure(TIGHT, BAND, hoard)["nhan"] == "áp lực, nghi găm giữ"
    assert fx_pressure(TIGHT, BAND, surplus)["nhan"] == "áp lực, cán cân thặng dư"
    assert fx_pressure(TIGHT, BAND, {"ly_do": "Chưa có"})["nhan"] == "áp lực"
    assert (fx_pressure(CALM, BAND, weak)["nhan"], fx_pressure(CALM, BAND, weak)["canh_bao"]) == ("chưa có áp lực", False)
    near = fx_pressure(CALM, {**BAND, "near_ceiling": True, "room": "0.004"}, surplus)
    assert (near["nhan"], near["canh_bao"], near["dau_hieu"]) == ("áp lực, cán cân thặng dư", True, ["tỷ giá Vietcombank cách trần dưới 1%"])


def test_a_missing_leading_sign_is_never_read_as_calm():
    none = {"room": None, "near_ceiling": None, "vcb": None}
    short = rate_gap(on=[], w1=[], m1=[], sofr=[])
    assert fx_pressure(CALM, none, {"ly_do": "x"})["nhan"] is None and "trần" in fx_pressure(CALM, none, {"ly_do": "x"})["ly_do"]
    assert fx_pressure(short, BAND, {"ly_do": "x"})["ly_do"] == "Cần 20 phiên có cả lãi suất 1 tuần và SOFR, kho có 0"
    assert fx_pressure(TIGHT, none, {"ly_do": "x"})["nhan"] == "áp lực"  # one sign is enough to say pressure
