"""Vĩ mô chu kỳ cho Claude (owner, 11/12/2026; specs 2026-12-11 lộ trình Fed, GDP Việt Nam, điều chỉnh hay đảo chiều): the Fed's
projections, the World Bank's yearly GDP and VN-Index's fall beside the rate direction, read from the stored public files."""

import json
from datetime import date, datetime

import pytest

from investment_agent.market.leading import MacroStore
from investment_agent.market.series import SeriesStore
from investment_agent.public_tools import PublicData


@pytest.fixture
def data(tmp_path):
    (tmp_path / "macro").mkdir()
    year = lambda y, m: {"year": y, "median": m, "low": None, "high": None, "gdp": None, "pce": None, "core_pce": None,  # noqa: E731
                         "unemployment": None}
    (tmp_path / "macro" / "fed-path.json").write_text(json.dumps({
        "updated_on": "2026-12-11", "source": "https://fred.stlouisfed.org/release/tables?rid=326", "told": "2026-12-09",
        "target": {"date": "2026-12-10", "lower": "4.00", "upper": "4.25"},
        "projections": [{"date": "2026-09-16", "longer_run": "3.2", "years": [year(2026, "4.1"), year(2027, "4.1")]},
                        {"date": "2026-12-09", "longer_run": "3.4", "years": [year(2026, "4.1"), year(2027, "4.6")]}]}), encoding="utf-8")
    (tmp_path / "macro" / "vn-gdp.json").write_text(json.dumps({"updated_on": "2026-12-11", "lastupdated": "2026-11-11", "errors": [],
                                                              "years": [{"year": 1996, "value": "9.34"}, {"year": 2022, "value": "8.54"},
                                                                        {"year": 2025, "value": "8.02"}]}), encoding="utf-8")
    (tmp_path / "macro" / "vn-gdp-forecasts.json").write_text(json.dumps({"version": 1, "forecasts": [{"id": "a", "indicator": "gdp",
        "year": 2026, "value": "9.2", "source_name": "World Bank", "source_url": None, "published": "2026-12-10"}]}), encoding="utf-8")
    MacroStore(tmp_path).upsert("fed_effr", [(date(2026, 12, 9), "3.89")], entry="auto")
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2025, 12, 31), "1784.49"), (datetime(2026, 5, 18), "1927.94"),
                                                                 (datetime(2026, 11, 26), "1629.68"), (datetime(2026, 12, 11), "1660.1")])
    return PublicData(tmp_path)


def test_the_fed_path_gives_the_latest_projections_against_the_round_before(data):
    out = data.lo_trinh_fed()
    assert out["date"] == "2026-12-09" and out["effr"] == {"date": "2026-12-09", "value": "3.89"}
    assert [(y["year"], y["median"], y["previous"], y["steps"]) for y in out["years"]] == [(2026, "4.1", "4.1", 0), (2027, "4.6", "4.1", 2)]
    assert "FRED" in out["nguon"] and "quy đổi" in out["ghi_chu"]


def test_gdp_gives_the_world_bank_s_years_only_never_the_owner_s_forecasts(data):
    out = data.gdp_viet_nam()
    assert out["nam_moi_nhat"]["year"] == 2025 and out["nam_moi_nhat"]["rank"] == 3
    assert out["cac_nam"][-1] == {"year": 2025, "value": "8.02"} and "du_bao" not in out and "forecasts" not in out
    assert "9.2" not in json.dumps(out)
    assert len(data.gdp_viet_nam(so_nam=1)["cac_nam"]) == 1
    MacroStore(data.root).upsert("wb_vn_cpi_yoy", [(date(2022, m, 28), "3.16") for m in range(1, 13)], entry="auto")
    rule = data.gdp_viet_nam()["nguyen_tac_vang"]  # Nguyên tắc vàng (MAI buổi 1, 19/12/2026)
    assert rule["nam"] == [{"nam": 2022, "gdp": "8.54", "cpi": "3.16", "chenh": "5.38", "bao_mon": False}] and rule["so_nam_bao_mon"] == 0
    MacroStore(data.root).upsert("vn_cpi_avg_ytd", [(date(2026, 11, 30), "4.44")], entry="auto")
    MacroStore(data.root).upsert("vn_core_cpi_avg_ytd", [(date(2026, 11, 30), "4.19")], entry="auto")
    avg = data.gdp_viet_nam()["lam_phat_binh_quan"]  # CPI bình quân từ đầu năm (MAI buổi 1); the owner's targets never leave the machine
    assert avg["nam"] == [{"nam": 2026, "so_thang": 11, "ngay": "2026-11-30", "cpi_binh_quan": "4.44", "lam_phat_co_ban": "4.19"}]
    assert "Cục Thống kê" in avg["luu_y"] and "chi_tieu" not in json.dumps(avg)


def test_the_phase_gives_vn_index_s_fall_beside_the_rate_direction(data):
    out = data.dieu_chinh_hay_dao_chieu(today=date(2026, 12, 11))
    assert out["year"]["change"] == "-0.0697" and out["deepest"]["depth"] == "-0.1547" and out["band"] == "correction"
    assert out["rates"] == {"basis": None, "phase": None} and "không kết luận" in out["ghi_chu"]


def test_each_says_what_is_missing(tmp_path):
    empty = PublicData(tmp_path)
    assert empty.lo_trinh_fed()["thieu"] is True
    assert empty.gdp_viet_nam()["thieu"] is True
    assert empty.dieu_chinh_hay_dao_chieu()["thieu"] is True


def test_the_indicator_groups_sort_the_stored_series_by_the_lesson_owner_19_12_2026(data):
    """Chỉ báo Dẫn dắt / Trùng / Trễ (MAI buổi 1) for Claude: the stored Vietnam series in the lesson's three groups."""
    MacroStore(data.root).upsert("vn_pmi", [(date(2026, 10, 31), "53.4"), (date(2026, 11, 30), "52.1")], entry="auto")
    out = data.nhom_chi_bao_vi_mo()
    groups = {g["ma"]: {r["ma"]: r for r in g["chi_bao"]} for g in out["nhom"]}
    assert groups["dan_dat"]["vn_pmi"]["gia_tri"] == "52.1" and groups["dan_dat"]["vn_pmi"]["huong"] == "giam"
    assert groups["tre"]["gdp"]["gia_tri"] == "8.02" and groups["tre"]["gdp"]["ngay"] == "2025"
    assert groups["dan_dat"]["vn_credit_ytd"]["gia_tri"] is None and "9.2" not in json.dumps(out)  # never the owner's forecasts


def test_the_transmission_gives_the_spread_and_the_directions_owner_19_12_2026(data):
    """Lãi suất ngắn–dài và truyền dẫn tiền tệ (MAI buổi 1, bước 4 và 5) for Claude: public series and OMO sessions only."""
    MacroStore(data.root).upsert("vn10y", [(date(2026, 12, 17), "4.45")], entry="auto")
    MacroStore(data.root).upsert("vn_interbank_on", [(date(2026, 12, 17), "2.16")], entry="auto")
    MacroStore(data.root).upsert("vn_interbank_1m", [(date(2026, 12, 17), "7.46")], entry="auto")
    out = data.truyen_dan_tien_te()
    assert out["lai_suat_ngan_dai"]["moi_nhat"]["chenh_mot_thang"] == "-3.01" and out["lai_suat_ngan_dai"]["moi_nhat"]["chenh_qua_dem"] == "2.29"
    assert out["truyen_dan"]["nhan"] is None and out["truyen_dan"]["ly_do_nhan"] == "Cần 21 phiên lãi suất liên ngân hàng 1 tháng, kho có 1"
    assert out["truyen_dan"]["omo"]["ly_do"] == "Chưa có phiên OMO nào trong kho" and "NHNN" in out["nguon"]
    MacroStore(data.root).upsert("vn_credit_ytd", [(date(2026, 9, 30), "11")], entry="auto")
    out = data.truyen_dan_tien_te()
    assert out["tin_dung_tien_mat"]["tin_dung"]["tang_so_cuoi_nam"] == "11" and "fisher" not in json.dumps(out)  # the owner's targets stay


def test_the_four_shocks_come_from_published_figures_owner_19_12_2026(data):
    """Bốn cú sốc cung – cầu (MAI buổi 3) for Claude."""
    from investment_agent.market.quarterly import QuarterStore
    QuarterStore(data.root).upsert({"2026-Q2": {"gdp": "6", "cpi": "5"}, "2026-Q3": {"gdp": "7", "cpi": "6"}})
    out = data.bon_cu_soc()
    assert out["hien_tai"]["loai"] == "cầu tích cực" and "Cục Thống kê" in out["nguon"]


def test_the_budget_is_given_beside_the_monetary_label_owner_19_12_2026(data):
    """Tài khóa và phối hợp chính sách (MAI buổi 3) for Claude: Cục Thống kê's figures only."""
    from investment_agent.market.fiscal import FiscalStore
    assert data.tai_khoa()["thieu"] is True
    FiscalStore(data.root).upsert({"2026-11-30": {"chi": "2300.4", "chi_du_toan": "72", "chi_cung_ky": "12", "dau_tu_cung_ky": "15"}})
    out = data.tai_khoa()
    assert out["tai_khoa"]["nhan"] == "mở rộng" and out["phoi_hop"]["ly_do"] == "Chưa có nhãn tiền tệ" and "Cục Thống kê" in out["nguon"]


def test_the_rate_corridor_is_given_from_the_state_bank_s_figures(data):
    """Hành lang lãi suất điều hành (MAI buổi 3, owner 19/12/2026) for Claude."""
    from investment_agent.market.policy_rates import PolicyRateStore
    assert data.hanh_lang_lai_suat()["thieu"] is True
    PolicyRateStore(data.root).add("rates", {"refinancing": {"value": "4.5", "decision": "1", "decided": "2023-06-16", "applied": "2023-03-19"}})
    out = data.hanh_lang_lai_suat()
    assert out["tran"]["ngay_lech"] is True and out["nhan"] is None and "NHNN" in out["nguon"]


def test_the_budget_tool_carries_the_public_debt_even_without_budget_figures(tmp_path):
    """Nợ công trong tai_khoa (owner, 20/12/2026): the page's own view, its sources and its missing parts."""
    from investment_agent.market.fiscal import FiscalStore
    from investment_agent.market.public_debt import DEBT_URL, refresh_external
    empty = PublicData(tmp_path).tai_khoa()
    assert empty["thieu"] is True and empty["no_cong"]["nuoc_ngoai_khu_vuc_cong"]["ly_do"].startswith("Chưa đọc được")
    FiscalStore(tmp_path).upsert({"2026-11-30": {"thu": "2600", "chi": "2300.4", "chi_cung_ky": "12", "dau_tu_cung_ky": "15"}})
    refresh_external(tmp_path, get=lambda url: '[{"lastupdated": "2026-12-16"}, [{"date": "2025", "value": %s}]]' % ("36e9" if url == DEBT_URL else "500e9"),
                     today=date(2026, 12, 20))
    out = PublicData(tmp_path).tai_khoa()
    year = next(y for y in out["no_cong"]["nam"] if y["nam"] == 2024)
    assert "thieu" not in out and (year["no_cong"], year["trang_thai"], year["cach_tran"]) == (["34.0"], "so_bo", ["26"])
    assert year["nguon"]["link"].startswith("https://") and "Bộ Tài chính" in out["nguon"] and "World Bank" in out["nguon"]
    assert out["no_cong"]["nuoc_ngoai_khu_vuc_cong"]["nam"] == [{"nam": 2025, "ty_usd": "36", "gdp": "7.2"}]


def test_the_exchange_rate_tool_gives_the_label_the_balance_and_the_reserves(tmp_path):
    """Áp lực tỷ giá (MAI buổi 4, 20/12/2026) for Claude: each part missing says why, the others stay."""
    from investment_agent.market.balance_of_payments import BopStore
    empty = PublicData(tmp_path).ap_luc_ty_gia()
    assert empty["thieu"] is True and empty["ap_luc"]["ly_do"]
    line = {k: "0" for k in ("hang_hoa", "dich_vu", "thu_nhap_dau_tu", "chuyen_giao", "von", "truc_tiep", "gian_tiep", "khac")}
    store = BopStore(tmp_path)
    store.add_quarters({"2026-Q2": {**line, "vang_lai": "-11101", "tai_chinh": "1899", "loi_sai_sot": "9283", "tong_the": "81", "nhap_khau": "160891"}}, "IMF")
    store.add_reserves({"2026-08": "84614"})
    out = PublicData(tmp_path).ap_luc_ty_gia()
    assert "thieu" not in out and out["can_can"]["quy"][0]["nhan"] == "nền tảng yếu" and out["can_can"]["du_tru"]["thang_nhap_khau"] == "1.6"
    assert "IMF" in out["nguon"] and "NHNN" in out["nguon"]
    macro = MacroStore(tmp_path)
    for name, value in (("usd_vnd_central", "25000"), ("usd_vnd_vcb", "26200"), ("sofr", "4.17"), ("vn_interbank_1w", "3")):
        macro.upsert(name, [(date(2026, 12, 18), value)], entry="auto")
    out = PublicData(tmp_path).ap_luc_ty_gia()
    assert (out["ap_luc"]["nhan"], out["ap_luc"]["cach_tran"], out["chenh_lai_suat"]["cac_phien"][0]["chenh"]) == ("áp lực, nền tảng yếu", "0.19", "-1.17")
    assert out["lam_phat"]["ly_do"].startswith("Chưa có tháng nào")
    macro.upsert("wb_vn_cpi_yoy", [(date(2026, 9, 30), "5.08")], entry="auto")
    macro.upsert("us_cpi_yoy", [(date(2026, 9, 1), "3.74")], entry="auto")
    out = PublicData(tmp_path).ap_luc_ty_gia()
    assert out["lam_phat"]["moi_nhat"]["chenh"] == "1.34" and "World Bank" in out["nguon"]


def _hose_bank_prices(root, days):
    """Six made-up banks that move with VN-Index, as the stored listing and price files."""
    from investment_agent.market.price_history import PriceHistoryStore
    names = [f"BK{i}" for i in range(6)]
    (root / "hose-listing.json").write_text(json.dumps({"listing": {"icb_names": {"8300": "Ngân hàng"}, "icb_codes": {s: "8300" for s in names}}}), encoding="utf-8")
    for s in names:
        PriceHistoryStore(root).save(s, {"symbol": s, "closes": [[d.isoformat(), v] for d, v in days]})
    return names


def test_the_sector_correlation_names_sectors_and_never_tickers_owner_20_12_2026(tmp_path):
    """Tương quan ngành (MAI buổi 5) for Claude: HOSE's sectors against VN-Index, the owner's labels."""
    from datetime import datetime, timedelta
    from investment_agent.market.series import SeriesStore
    assert PublicData(tmp_path).tuong_quan_nganh()["thieu"] is True
    start, days, price = date(2025, 1, 1), [], 100.0
    for i in range(300):
        price *= 1.02 if i % 3 else 0.97
        days.append((start + timedelta(days=i), f"{price:.4f}"))
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), v) for d, v in days])
    assert "HOSE" in PublicData(tmp_path).tuong_quan_nganh()["ly_do"]
    names = _hose_bank_prices(tmp_path, days)
    out = PublicData(tmp_path).tuong_quan_nganh()
    assert [(r["nganh"], r["so_ma"], r["nhan"]) for r in out["nganh"]] == [("Ngân hàng", 6, "tấn công")]
    assert out["nganh"][0]["khung"][1]["ly_do"] and "VNDirect" in out["nguon"]
    assert "chủ sở hữu đặt" in out["luu_y"] and "bạn" not in out["luu_y"] and not any(s in json.dumps(out) for s in names)


def test_the_investment_clock_gives_the_phase_and_the_count_of_years_owner_20_12_2026(data):
    """Đồng hồ đầu tư (MAI buổi 5) for Claude: the lesson's claim beside what the sectors did, no ticker and no allocation."""
    from investment_agent.market.quarterly import QuarterStore
    assert PublicData(data.root / "empty").dong_ho_dau_tu()["thieu"] is True
    QuarterStore(data.root).upsert({"2026-Q2": {"gdp": "6", "cpi": "5"}, "2026-Q3": {"gdp": "7", "cpi": "4"}})
    out = data.dong_ho_dau_tu()
    assert out["hien_tai"]["pha"] == "phục hồi" and out["nganh"] == [] and "giá" in out["ly_do_nganh"]
    assert out["cac_pha"]["phục hồi"]["tai_san"] == "Cổ phiếu" and "World Bank" in out["nguon"]
    names = _hose_bank_prices(data.root, [(date(y, 12, 30), str(v)) for y, v in ((2023, 10), (2024, 11), (2025, 12))])
    out = data.dong_ho_dau_tu()
    assert [r["nganh"] for r in out["nganh"]] == ["Ngân hàng"] and "ly_do_nganh" not in out
    assert set(out["nganh"][0]["pha"]["phục hồi"]) == {"bai_neu", "hon", "so_nam", "nam"} and not any(s in json.dumps(out) for s in names)
