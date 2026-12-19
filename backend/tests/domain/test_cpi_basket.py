from decimal import Decimal

from investment_agent.domain.cpi_basket import cpi_basket


def test_the_basket_is_the_statistics_office_s_2025_2030_weights_and_adds_up_to_100():
    b = cpi_basket()
    weights = {r["id"]: Decimal(r["quyen_so"]) for r in b["nhom"]}
    assert sum(weights.values()) == Decimal("100") and len(weights) == 13
    assert weights["luong_thuc"] + weights["thuc_pham"] + weights["an_ngoai"] == Decimal("35.82")  # Hàng ăn và dịch vụ ăn uống
    assert weights["nha_o"] == Decimal("22.7") and weights["giao_thong"] == Decimal("9.98")


def test_the_basket_names_its_source_and_what_leads_each_group():
    b = cpi_basket()
    assert b["nguon"].startswith("Cục Thống kê") and b["link"].startswith("https://www.nso.gov.vn/") and "2025–2030" in b["nguon"]
    leads = {r["id"]: r["dan_dat"] for r in b["nhom"]}
    assert "thịt lợn" in leads["thuc_pham"] and "thép" in leads["nha_o"] and "xăng" in leads["giao_thong"]
    assert leads["giao_duc"] is None  # the lesson names none: left blank
    assert "giả định" in b["luu_y"]
