"""Nợ công (spec 2026-12-20): the Ministry's yearly figures against the National Assembly's ceiling, and the World Bank's external part."""
from datetime import date

from investment_agent.domain.public_debt import public_debt_view
from investment_agent.market.public_debt import load_public_debt

OFFICIAL = {"nguon": {"a": {"ten": "Quyết định thử", "link": "https://x.vn/a", "doc_ngay": "2026-01-01"}, "b": {"ten": "Nghị quyết thử", "link": "https://x.vn/b", "doc_ngay": "2026-01-01"}},
            "nam": [{"nam": 2020, "trang_thai": "thuc_hien", "nguon": "a", "no_cong": "55.9"}, {"nam": 2024, "trang_thai": "so_bo", "nguon": "a", "no_cong": "34.0", "chinh_phu": "31.8"},
                    {"nam": 2025, "trang_thai": "uoc_tinh", "nguon": "a", "no_cong": ["35", "36"]}],
            "tran": [{"tu": 2021, "den": 2025, "nguon": "b", "no_cong": "60", "canh_bao": "55"}]}
DAY = date(2026, 12, 20)


def view(official=OFFICIAL, external=None, today=DAY):
    return public_debt_view(official, external or {}, today=today)


def test_each_year_keeps_its_status_and_source_and_the_distance_to_its_own_ceiling():
    years = {y["nam"]: y for y in view()["nam"]}
    assert (years[2024]["no_cong"], years[2024]["trang_thai"], years[2024]["cach_tran"], years[2024]["nguon"]["ten"]) == (["34.0"], "so_bo", ["26"], "Quyết định thử")
    assert years[2024]["chinh_phu"] == ["31.8"] and years[2024]["bao_lanh"] is None
    assert years[2025]["no_cong"] == ["35", "36"] and years[2025]["cach_tran"] == ["24", "25"]  # both ends, never the middle


def test_a_year_outside_every_ceiling_period_has_no_distance_and_says_so():
    year = view()["nam"][0]
    assert year["cach_tran"] is None and year["ly_do_tran"] == "Chưa có trần đã kiểm tra cho năm 2020" and year["vuot_canh_bao"] is None


def test_the_warning_level_of_the_period_marks_a_year_from_its_upper_end():
    high = {**OFFICIAL, "nam": [{"nam": 2025, "trang_thai": "uoc_tinh", "nguon": "a", "no_cong": ["54", "55"]}]}
    assert view(high)["nam"][0]["vuot_canh_bao"] is True and view()["nam"][1]["vuot_canh_bao"] is False


def test_from_october_last_year_s_published_figure_is_due_and_an_estimate_does_not_stand_for_it():
    assert view()["nhac"] == "Chưa có số nợ công chính thức năm 2025; số chính thức mới nhất là năm 2024"
    assert view(today=date(2026, 9, 30))["nhac"] is None
    assert view(today=date(2027, 1, 5))["nhac"].startswith("Chưa có số nợ công chính thức năm 2025")  # still the year that was due
    done = {**OFFICIAL, "nam": [*OFFICIAL["nam"][:2], {"nam": 2025, "trang_thai": "so_bo", "nguon": "a", "no_cong": "35.2"}]}
    assert view(done)["nhac"] is None


def test_the_external_part_is_shown_in_dollars_and_of_the_same_year_s_gdp():
    ext = {"lastupdated": "2026-12-16", "errors": [], "years": [{"year": 2019, "debt": "50000000000", "gdp": None}, {"year": 2020, "debt": "55651420551.4", "gdp": "346615738537.796"}]}
    out = view(external=ext)["nuoc_ngoai_khu_vuc_cong"]
    assert out["nam"] == [{"nam": 2019, "ty_usd": "50", "gdp": None}, {"nam": 2020, "ty_usd": "55.7", "gdp": "16.1"}] and out["ly_do"] is None
    assert view()["nuoc_ngoai_khu_vuc_cong"]["ly_do"] == "Chưa đọc được nợ nước ngoài của khu vực công từ World Bank"


def test_the_stored_file_names_a_known_source_for_every_figure_and_its_periods_do_not_overlap():
    data = load_public_debt()
    assert all(r["nguon"] in data["nguon"] for r in [*data["nam"], *data["tran"]]) and all(s["link"].startswith("https://") for s in data["nguon"].values())
    assert [y["nam"] for y in data["nam"]] == sorted({y["nam"] for y in data["nam"]})
    assert all(a["den"] < b["tu"] for a, b in zip(data["tran"], data["tran"][1:]))
    assert {y["trang_thai"] for y in data["nam"]} <= {"thuc_hien", "dieu_chinh", "so_bo", "uoc_tinh"}
