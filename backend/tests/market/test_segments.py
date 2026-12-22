"""Thuyết minh Báo cáo bộ phận (owner, 21/12/2026; docs/superpowers/specs/2026-12-21-bao-cao-bo-phan-design.md, bước 2): the note as read
from Kho toàn văn BCTC, "chỉ một bộ phận" when the company says so, and table rows only when the segments add up to the Tổng column."""

import gzip
import json

from investment_agent.market.segments import segment_view

POLICY = ("3.24 Thông tin theo bộ phận\nHoạt động chính của Tập đoàn là xây dựng. Do đó, Ban Tổng Giám đốc nhận định là Tập đoàn chỉ có một bộ\n"
          "phận theo hoạt động kinh doanh và khu vực địa lý. Theo đó, Tập đoàn không trình bày thông tin theo bộ phận.\n"
          "3.25 Các bên liên quan\nCác bên được coi là bên liên quan.")

NOTE = ("25. KHOẢN MỤC NGOÀI BẢNG CÂN ĐỐI KẾ TOÁN\nNợ khó đòi đã xử lý 1.000\n"
        "26. BỘ PHẬN THEO LĨNH VỰC KINH DOANH\nTổng Công ty có 2 bộ phận: vận tải và thương mại.\n"
        "Số cuối năm Vận tải Thương mại Tổng\nVND VND VND\n"
        "Tài sản bộ phận 1.000.000 400.000 1.400.000\nTài sản không phân bổ 50.000\n"
        "Nợ phải trả bộ phận 600.000 300.000 900.000\n"
        "Số đầu năm Vận tải Thương mại Tổng\nVND VND VND\n"
        "Tài sản bộ phận 8.000.000 300.000 1.100.000\n"  # an OCR slip: the segments do not add up to the Tổng column
        "Nợ phải trả bộ phận 500.000 200.000 700.000\n")
INCOME = ("Năm nay\nVận tải Thương mại Loại trừ Tổng\nVND VND VND VND\n"
          "Doanh thu thuần 900.000 600.000 (100.000) 1.400.000\nGiá vốn 700.000 550.000 (100.000) 1.150.000\n"
          "Lợi nhuận trước thuế 80.000 (20.000) - 60.000\n"
          "Năm trước\nVận tải Thương mại Loại trừ Tổng\nVND VND VND VND\n"
          "Doanh thu thuần 800.000 500.000 (50.000) 1.250.000\n"
          "27. NGHIỆP VỤ VỚI CÁC BÊN LIÊN QUAN\nCông ty mẹ 1.000.000 2.000.000 3.000.000\n")


def store(tmp_path, pages, ma="PVT", nam="2025"):
    path = tmp_path / "bctc-text" / ma / f"{nam}.json.gz"
    path.parent.mkdir(parents=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump({"ma": ma, "nam": nam, "nguon": "https://x.vn/bctc.pdf", "tieu_de": "BCTC năm 2025", "lay_luc": "2026-12-22T02:00:00+00:00",
                   "trang": pages}, f, ensure_ascii=False)


def test_no_text_kept_yet_says_why(tmp_path):
    out = segment_view(tmp_path, "PVT")
    assert out["thieu"] is True and "08:30" in out["ly_do"]


def test_a_company_with_one_segment_is_told_in_its_own_words(tmp_path):
    store(tmp_path, ["Bảng cân đối", POLICY])
    out = segment_view(tmp_path, "PVT")
    assert out["thieu"] is False and out["nam"] == "2025" and out["nguon"] == "https://x.vn/bctc.pdf"
    assert [m["tieu_de"] for m in out["muc"]] == ["3.24 Thông tin theo bộ phận"] and out["muc"][0]["trang"] == [2]
    assert "3.25" not in out["muc"][0]["van_ban"]
    assert out["mot_bo_phan"] == ["Do đó, Ban Tổng Giám đốc nhận định là Tập đoàn chỉ có một bộ phận theo hoạt động kinh doanh và khu vực địa lý.",
                                  "Theo đó, Tập đoàn không trình bày thông tin theo bộ phận."]
    assert out["bang"] == []


def test_rows_are_taken_only_when_the_segments_add_up_to_the_total(tmp_path):
    store(tmp_path, ["Bảng cân đối", NOTE, INCOME])
    out = segment_view(tmp_path, "PVT")
    assert [m["tieu_de"] for m in out["muc"]] == ["26. BỘ PHẬN THEO LĨNH VỰC KINH DOANH"] and out["muc"][0]["trang"] == [2, 3]
    assert "NGHIỆP VỤ" not in out["muc"][0]["van_ban"] and out["mot_bo_phan"] == []
    end, start, year, prior = out["bang"]
    assert end["ky"] == "nay" and end["cot"] == ["Vận tải", "Thương mại", "Tổng"] and end["trang"] == 2
    assert end["tieu_de_cot"] == "Số cuối năm Vận tải Thương mại Tổng"
    assets, debt = end["dong"]
    assert assets == {"nhan": "Tài sản bộ phận", "khoa": "tai_san", "so": [1000000, 400000, 1400000], "ty_trong": [71.4, 28.6]}
    assert debt["khoa"] == "no_phai_tra" and debt["so"] == [600000, 300000, 900000]
    assert end["tai_san_thuan"] == [400000, 100000, 500000]
    assert start["ky"] == "truoc" and [d["nhan"] for d in start["dong"]] == ["Nợ phải trả bộ phận"] and start["tai_san_thuan"] is None
    assert out["khong_khop"] == [{"nhan": "Tài sản bộ phận", "trang": 2, "ky": "truoc"}]
    assert year["cot"] == ["Vận tải", "Thương mại", "Loại trừ", "Tổng"] and year["ky"] == "nay" and year["trang"] == 3
    revenue, cost, pbt = year["dong"]
    assert revenue["so"] == [900000, 600000, -100000, 1400000] and revenue["khoa"] == "doanh_thu"
    assert revenue["ty_trong"] == [64.3, 42.9, -7.1]
    assert cost["khoa"] == "gia_von" and pbt["khoa"] == "lntt" and pbt["so"] == [80000, -20000, 0, 60000]
    assert prior["ky"] == "truoc" and prior["dong"][0]["so"] == [800000, 500000, -50000, 1250000]
    # LNTT trên tài sản thuần: the year's pre-tax profit over the year-end net assets of the same segments
    assert out["ty_suat"] == {"cot": ["Vận tải", "Thương mại"], "lntt": [80000, -20000], "tai_san_thuan": [400000, 100000],
                              "phan_tram": [20.0, -20.0], "trang": [3, 2]}
    assert out["so_sanh"] == [{"khoa": "no_phai_tra", "nhan": "Nợ phải trả bộ phận", "cot": ["Vận tải", "Thương mại", "Tổng"],
                               "nay": [600000, 300000, 900000], "truoc": [500000, 200000, 700000], "thay_doi": [20.0, 50.0, 28.6]},
                              {"khoa": "doanh_thu", "nhan": "Doanh thu thuần", "cot": ["Vận tải", "Thương mại", "Loại trừ", "Tổng"],
                               "nay": [900000, 600000, -100000, 1400000], "truoc": [800000, 500000, -50000, 1250000],
                               "thay_doi": [12.5, 20.0, None, 12.0]}]


def test_columns_are_numbered_when_the_header_cannot_be_split_and_another_note_s_table_is_not_taken(tmp_path):
    note = ("30. BÁO CÁO BỘ PHẬN\nCuối năm bất động sản khu công nghiệp Tổng\n"
            "Tài sản bộ phận 300 200 500\n31. TÀI SẢN CỐ ĐỊNH HỮU HÌNH\nNguyên giá 100 200 300\n")
    store(tmp_path, [note])
    out = segment_view(tmp_path, "PVT")
    (table,) = out["bang"]
    assert table["cot"] is None and table["tieu_de_cot"] == "Cuối năm bất động sản khu công nghiệp Tổng"
    assert table["dong"][0]["so"] == [300, 200, 500]


def test_a_statement_without_the_note_says_so(tmp_path):
    store(tmp_path, ["Bảng cân đối kế toán\nTiền 1.000"])
    out = segment_view(tmp_path, "PVT")
    assert out["thieu"] is False and out["muc"] == [] and out["bang"] == [] and "Không thấy mục" in out["ghi_chu"]


def test_ocr_noise_before_the_next_heading_ends_the_note_and_a_period_only_line_closes_the_table(tmp_path):
    """Read on real scans (21/12/2026): "l 38 THUYẾT MINH …" still ends the note, "(“BCLCTT”) HỢP NHẤT" is not a column header, a
    two-column "Năm nay Năm trước" table after a Tổng table is not read as its rows, and a stray letter is not a row."""
    note = ("37 BÁO CÁO BỘ PHẬN\nNăm nay\nVận tải Thương mại Tổng\nVND VND VND\nGiá vốn 700 300 1.000\n"
            "h Năm nay Năm trước\nVND VND\nVận tải nội địa 400 350\nì 5.134 1.792\n"
            "l 38 THUYẾT MINH CHO CÁC KHOẢN MỤC TRÊN BÁO CÁO LƯU CHUYỂN TIỀN TỆ\n(“BCLCTT”) HỢP NHẤT\n2025 2024\n"
            "Chia cổ tức bằng cổ phiếu 1.011 909\n")
    store(tmp_path, [note])
    out = segment_view(tmp_path, "PVT")
    assert out["muc"][0]["van_ban"].endswith("ì 5.134 1.792")
    (table,) = out["bang"]
    assert table["ky"] == "nay" and [d["nhan"] for d in table["dong"]] == ["Giá vốn"]
    # the two-column table is read on its own (21/12/2026): its line does not add up to the total under it, in either year
    assert out["khong_khop"] == [{"nhan": "Vận tải nội địa", "trang": 1, "ky": "nay"}, {"nhan": "Vận tải nội địa", "trang": 1, "ky": "truoc"}]
    assert out["bang_hai_ky"] == []


def test_the_public_tool_gives_the_note_and_says_the_figures_come_from_a_scan(tmp_path):
    from investment_agent.public_tools import PublicData
    store(tmp_path, ["Bảng cân đối", POLICY])
    out = PublicData(tmp_path).bao_cao_bo_phan("pvt")
    assert out["ma"] == "PVT" and out["mot_bo_phan"] and "cộng khớp" in out["luu_y"] and "OCR" in out["luu_y"]
    assert PublicData(tmp_path).bao_cao_bo_phan("x!")["thieu"] is True
    assert PublicData(tmp_path).bao_cao_bo_phan("ABC")["thieu"] is True


def test_a_bank_table_with_a_header_split_over_two_lines_units_run_together_and_a_label_on_two_lines(tmp_path):
    """Read on the store (21/12/2026): "Cho thuê" above the header line, "TriệuVND", and a row label carried over from the line above."""
    note = ("46 BÁO CÁO BỘ PHẬN\n46.1 Bộ phận chia theo lĩnh vực kinh doanh\nCho năm tài chính kết thúc ngày 31 tháng 12 năm 2025\n- Cho thuê -\n"
            "Ngân hàng Chứng khoán tài chính Loại trừ Tổng cộng\nTriệu VND TriệuVND TriệuVND TriệuVND Triệu VND\n"
            "1.Thu nhập lãi 500 40 10 (50) 500\nKết quả kinh doanh trước chi phí\ndự phòng rủi ro 300 20 5 (5) 320\n"
            "Kết quả kinh doanh bộ phận 250 20 5 (5) 270\n")
    store(tmp_path, [note])
    out = segment_view(tmp_path, "PVT")
    (table,) = out["bang"]
    assert table["ky"] == "nay" and table["cot"] is None and table["don_vi"] == "Triệu VND"
    assert [d["nhan"] for d in table["dong"]] == ["1.Thu nhập lãi", "Kết quả kinh doanh trước chi phí dự phòng rủi ro", "Kết quả kinh doanh bộ phận"]
    assert table["dong"][2]["khoa"] == "loi_nhuan_bo_phan" and out["khong_khop"] == []


def test_bank_style_row_labels_name_assets_and_liabilities():
    from investment_agent.market.segments import _key
    assert _key("III. Tài sản") == "tai_san" and _key("IV.Nợ phải trả") == "no_phai_tra" and _key("Tống tải sản tại ngày cuối nắm") == "tai_san"
    assert _key("2. Tài sản cố định") is None and _key("1. Nợ phải trả khách hàng bên ngoài") is None and _key("1.Thu nhập lãi") is None


def test_a_revenue_row_that_adds_up_is_suggested_as_a_yearly_stacked_group_with_its_source(tmp_path):
    """Gợi ý nhập Số liệu vận hành (owner, 21/12/2026, bước 4): nothing is saved here; the owner checks each figure and saves."""
    from investment_agent.market.segments import operating_suggestions
    store(tmp_path, ["Bảng cân đối", NOTE, INCOME])
    s = operating_suggestions(segment_view(tmp_path, "PVT"))[0]  # the LNTT group follows (Lợi nhuận theo mảng)
    assert s["nhom_id"] == "doanh-thu-theo-mang" and s["ten"] == "Doanh thu theo mảng" and s["don_vi"] == "VND"
    assert s["series"] == ["Vận tải", "Thương mại", "Loại trừ"]  # with the eliminations, so the group's total is the Tổng column
    assert s["ky"] == [{"ky": "2025", "values": {"Vận tải": "900000", "Thương mại": "600000", "Loại trừ": "-100000"}, "tong": "1400000",
                        "nguon": "BCTC năm 2025, thuyết minh Báo cáo bộ phận, trang 3: https://x.vn/bctc.pdf"},
                       {"ky": "2024", "values": {"Vận tải": "800000", "Thương mại": "500000", "Loại trừ": "-50000"}, "tong": "1250000",
                        "nguon": "BCTC năm 2025, thuyết minh Báo cáo bộ phận, trang 3 (năm trước): https://x.vn/bctc.pdf"}]


def test_columns_not_split_are_suggested_numbered_with_the_header_as_read_for_the_owner_to_name_owner_21_12_2026(tmp_path):
    """Cho gợi ý cả khi không tách được tên cột: the owner names each line before the group is made; nothing is guessed."""
    from investment_agent.market.segments import operating_suggestions
    store(tmp_path, ["30. BÁO CÁO BỘ PHẬN\nCuối năm bất động sản khu công nghiệp Tổng\nDoanh thu 300 200 500\n"])
    (s,) = operating_suggestions(segment_view(tmp_path, "PVT"))
    assert s["series"] == ["Cột 1", "Cột 2"] and s["can_dat_ten"] is True
    assert s["tieu_de_cot"] == "Cuối năm bất động sản khu công nghiệp Tổng"
    assert s["ky"][0]["values"] == {"Cột 1": "300", "Cột 2": "200"}


def test_no_suggestion_without_a_revenue_or_profit_row(tmp_path):
    from investment_agent.market.segments import operating_suggestions
    store(tmp_path, ["30. BÁO CÁO BỘ PHẬN\nCuối năm Vận tải Thương mại Tổng\nGiá vốn 300 200 500\n"])
    assert operating_suggestions(segment_view(tmp_path, "PVT")) == []
    assert operating_suggestions({"thieu": True}) == []


def test_a_profit_row_that_adds_up_is_suggested_too_named_by_its_kind_owner_21_12_2026(tmp_path):
    """Lợi nhuận theo mảng: LNTT first, then the segment result, then gross profit; one kind a group, so years are not mixed."""
    from investment_agent.market.segments import operating_suggestions
    store(tmp_path, ["Bảng cân đối", NOTE, INCOME])
    revenue, profit = operating_suggestions(segment_view(tmp_path, "PVT"))
    assert revenue["nhom_id"] == "doanh-thu-theo-mang" and revenue["can_dat_ten"] is False
    assert profit["nhom_id"] == "lntt-theo-mang" and profit["ten"] == "LNTT theo mảng"
    assert profit["series"] == ["Vận tải", "Thương mại", "Loại trừ"]
    assert profit["ky"] == [{"ky": "2025", "values": {"Vận tải": "80000", "Thương mại": "-20000", "Loại trừ": "0"}, "tong": "60000",
                             "nguon": "BCTC năm 2025, thuyết minh Báo cáo bộ phận, trang 3: https://x.vn/bctc.pdf"}]  # the prior table has no LNTT row


def test_gross_profit_is_suggested_when_the_note_has_no_pre_tax_profit(tmp_path):
    from investment_agent.market.segments import operating_suggestions
    note = ("30. BÁO CÁO BỘ PHẬN\nNăm nay\nVận tải Thương mại Tổng\nVND VND VND\nLợi nhuận gộp 70 30 100\n"
            "Năm trước\nVận tải Thương mại Tổng\nVND VND VND\nLợi nhuận gộp 60 20 80\nLợi nhuận trước thuế 50 10 60\n")
    store(tmp_path, [note])
    (s,) = operating_suggestions(segment_view(tmp_path, "PVT"))
    assert s["ten"] == "Lợi nhuận gộp theo mảng" and [p["ky"] for p in s["ky"]] == ["2025", "2024"]


def test_an_unnamed_prior_year_is_matched_only_by_the_same_header_and_width():
    from investment_agent.market.segments import operating_suggestions
    def table(ky, header, nums):
        return {"ky": ky, "cot": None, "tieu_de_cot": header, "trang": 1, "don_vi": None, "tai_san_thuan": None,
                "dong": [{"nhan": "Doanh thu", "khoa": "doanh_thu", "so": nums, "ty_trong": []}]}
    view = {"thieu": False, "nam": "2025", "nguon": None, "bang": [table("nay", "Năm nay bất động sản khác Tổng", [3, 2, 5]),
                                                                  table("truoc", "Năm trước miền bắc miền nam Tổng", [1, 1, 2]),
                                                                  table("truoc", "Năm trước bất động sản khác Tổng", [2, 2, 4])]}
    (s,) = operating_suggestions(view)
    assert [p["ky"] for p in s["ky"]] == ["2025", "2024"] and s["ky"][1]["values"] == {"Cột 1": "2", "Cột 2": "2"}


REGION = ("26. BỘ PHẬN THEO LĨNH VỰC KINH DOANH\nBộ phận theo khu vực địa lý\nChi tiết doanh thu vận tải theo khu vực địa lý như sau:\n"
          "h Năm nay Năm trước\nVND VND\n¿ Doanh thu vận tải\n: Vận tải nội địa S.124.8901.371 2.868.000\nVận tải quốc tế 6.733.000 6.173.000\n"
          "\\ 9.857.000 9.041.000\n\\ Giá vốn vận tải\nVận tải nội địa 2.240.000 1.994.000\nVận tải quốc tế 5.575.000 4.924.000\n"
          "7.815.000 6.918.000\nDo đặc thù kinh doanh vận tải bằng tàu biển, không tách được tài sản.\n"
          "27. DOANH THU THUẦN VỀ BÁN HÀNG\nNăm nay Năm trước\nDịch vụ vận tải 9.857.000 9.041.000\n16.012.000 11.732.000\n")


def test_two_column_tables_by_region_are_read_column_by_column_when_the_lines_add_up_to_the_total_owner_21_12_2026(tmp_path):
    """Đọc thêm bảng hai cột theo khu vực: "Năm nay Năm trước", a block title, lines, and a total line without a label."""
    store(tmp_path, [REGION])
    out = segment_view(tmp_path, "PVT")
    revenue, cost = out["bang_hai_ky"]
    assert revenue["tieu_de"] == "Doanh thu vận tải" and revenue["khoa"] == "doanh_thu" and revenue["trang"] == 1 and revenue["don_vi"] == "VND"
    # the year's first line was misread, so the year has no figures; the prior year adds up
    assert revenue["nay"] is None and revenue["truoc"] == {"dong": [{"nhan": "Vận tải nội địa", "so": 2868000, "ty_trong": 31.7},
                                                                     {"nhan": "Vận tải quốc tế", "so": 6173000, "ty_trong": 68.3}], "tong": 9041000}
    assert cost["tieu_de"] == "Giá vốn vận tải" and cost["khoa"] == "gia_von"
    assert [d["so"] for d in cost["nay"]["dong"]] == [2240000, 5575000] and cost["nay"]["tong"] == 7815000
    assert cost["truoc"]["tong"] == 6918000 and cost["thay_doi"] == [12.3, 13.2, 13.0]
    assert revenue["thay_doi"] is None
    assert {"nhan": "Doanh thu vận tải", "trang": 1, "ky": "nay"} in out["khong_khop"]
    assert all(b["tieu_de"] != "Dịch vụ vận tải" for b in out["bang_hai_ky"])  # note 27 is not the segment note


def test_two_column_blocks_of_revenue_or_profit_are_suggested_named_by_their_title_each_year_that_adds_up_owner_21_12_2026(tmp_path):
    """Gợi ý Số liệu vận hành từ bảng khu vực: the lines are the group's lines (named as read), the block's title its name; a year
    whose lines do not add up is left out; cost blocks are not suggested."""
    from investment_agent.market.segments import operating_suggestions
    store(tmp_path, [REGION])
    (s,) = operating_suggestions(segment_view(tmp_path, "PVT"))
    assert s["nhom_id"] == "doanh-thu-van-tai" and s["ten"] == "Doanh thu vận tải" and s["don_vi"] == "VND"
    assert s["series"] == ["Vận tải nội địa", "Vận tải quốc tế"] and s["can_dat_ten"] is False
    assert s["ky"] == [{"ky": "2024", "values": {"Vận tải nội địa": "2868000", "Vận tải quốc tế": "6173000"}, "tong": "9041000",
                        "nguon": "BCTC năm 2025, thuyết minh Báo cáo bộ phận, trang 1 (năm trước): https://x.vn/bctc.pdf"}]


def test_a_two_column_block_without_a_title_is_named_by_its_kind_and_lines_named_twice_are_not_suggested():
    from investment_agent.market.segments import operating_suggestions
    def block(title, key, labels, now, before):
        def year(values):
            return {"dong": [{"nhan": n, "so": v, "ty_trong": None} for n, v in zip(labels, values)], "tong": sum(values)}
        return {"trang": 4, "tieu_de": title, "khoa": key, "don_vi": None, "nay": year(now), "truoc": year(before), "thay_doi": None}
    view = {"thieu": False, "nam": "2025", "nguon": None, "bang": [],
            "bang_hai_ky": [block(None, "lntt", ["Miền Bắc", "Miền Nam"], [3, 2], [1, 1]),
                            block("Doanh thu", "doanh_thu", ["Miền Bắc", "Miền Bắc"], [3, 2], [1, 1])]}
    (s,) = operating_suggestions(view)
    assert s["ten"] == "LNTT theo mảng" and s["don_vi"] == "VND" and [p["ky"] for p in s["ky"]] == ["2025", "2024"]
    assert s["ky"][0] == {"ky": "2025", "values": {"Miền Bắc": "3", "Miền Nam": "2"}, "tong": "5",
                          "nguon": "BCTC năm 2025, thuyết minh Báo cáo bộ phận, trang 4"}


def test_a_table_without_a_period_line_takes_the_one_its_asset_and_liability_rows_name_owner_22_12_2026(tmp_path):
    """Read on the store (22/12/2026): the period above the header OCR'd as "Năm202s", the rows saying "tại ngày cuối năm" themselves."""
    note = ("46 BÁO CÁO BỘ PHẬN\nBáo cáo bộ phận theo khu vực địa lý\n_-..  Năm202s  ^é~“c~>= cc\n"
            "Trong nước Nước ngoài Điều chỉnh hợp nhất Tổng cộng\nTriệu VND Triệu VND Triệu VND Triệu VND\n"
            "Kết quả kinh doanh bộ phận 300 20 (20) 300\n"
            "Tổng tài sản tại ngày cuối năm 4.000 500 (100) 4.400\nTổng nợ phải trả tại ngày cuối năm 3.000 400 (100) 3.300\n")
    store(tmp_path, [note])
    out = segment_view(tmp_path, "PVT")
    (table,) = out["bang"]
    assert table["ky"] == "nay" and table["tai_san_thuan"] == [1000, 100, 0, 1100]
    assert out["ty_suat"]["phan_tram"] == [30.0, 20.0] and out["ty_suat"]["lntt"] == [300, 20]


def test_rows_naming_different_periods_or_none_leave_the_table_without_one():
    from investment_agent.market.segments import _row_period
    assert _row_period(["Tổng tài sản tại ngày cuối năm", "Tổng nợ phải trả tại ngày 31 tháng 12 năm 2025"], 2025) == "nay"
    assert _row_period(["Tổng tài sản đầu năm"], 2025) == "truoc"
    assert _row_period(["Tổng tài sản tại ngày cuối năm", "Tổng nợ phải trả đầu năm"], 2025) is None
    assert _row_period(["Tổng tài sản", "Tổng nợ phải trả"], 2025) is None
