"""Đóng góp vào CPI theo nhóm hàng (MAI buổi 2.2, owner 19/12/2026): the weights of Vietnam's CPI basket for 2025-2030 (base year 2024,
used from November 2025) as Cục Thống kê's infographic gives them, read 19/12/2026. The lesson's 34/19/10% belong to the basket before.
Food is kept in its three published parts, so a pork price is not spread over rice and eating out. What leads each group is the
lesson's; a group it names nothing for stays blank. The price changes are the owner's assumptions, typed on the page and never stored."""

from __future__ import annotations

SOURCE = "Cục Thống kê, Phương án điều tra giá tiêu dùng (CPI) giai đoạn 2025–2030 (năm gốc 2024), quyền số cả nước"
LINK = "https://www.nso.gov.vn/wp-content/uploads/2026/01/DVG_Infographics-CPI-1.pdf"
GROUPS = (("luong_thuc", "Lương thực", "4.15", None),
          ("thuc_pham", "Thực phẩm", "22.32", "Giá thịt lợn"),
          ("an_ngoai", "Ăn uống ngoài gia đình", "9.35", None),
          ("do_uong", "Đồ uống và thuốc lá", "1.75", None),
          ("may_mac", "May mặc, mũ nón, giày dép", "3.52", None),
          ("nha_o", "Nhà ở, điện, nước, chất đốt và vật liệu xây dựng", "22.7", "Giá thuê nhà, giá thép xây dựng"),
          ("gia_dinh", "Thiết bị và đồ dùng gia đình", "5.14", None),
          ("y_te", "Thuốc và dịch vụ y tế", "4.66", None),
          ("giao_thong", "Giao thông", "9.98", "Giá xăng RON 95, RON 92 và dầu diesel"),
          ("thong_tin", "Thông tin và truyền thông", "3.74", None),
          ("giao_duc", "Giáo dục", "5.97", None),
          ("van_hoa", "Văn hóa, giải trí và du lịch", "3.14", None),
          ("khac", "Hàng hóa và dịch vụ khác", "3.58", None))
NOTE = ("Đóng góp = mức tăng giá giả định của cả nhóm × quyền số. Giá một mặt hàng (thịt lợn, xăng) tăng không có nghĩa cả nhóm tăng bằng "
        "chừng ấy: quyền số từng mặt hàng không có trong nguồn. Đây là phép tính theo giả định của bạn, không phải dự báo, và không được lưu.")


def cpi_basket() -> dict:
    return {"nhom": [{"id": i, "ten": name, "quyen_so": weight, "dan_dat": leads} for i, name, weight, leads in GROUPS],
            "nam_goc": 2024, "nguon": SOURCE, "link": LINK, "luu_y": NOTE}
