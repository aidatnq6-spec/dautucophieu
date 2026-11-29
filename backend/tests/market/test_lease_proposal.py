"""Đọc giúp bảng kỳ hạn tiền thuê (owner, 29/11/2026): proposed only when the terms add up to the total printed with them."""

from investment_agent.market.lease_proposal import lease_proposals

NOTE = """32 . CÁC KHOẢN MỤC NGOÀI BÁO CÁO TÌNH HÌNH TÀI CHÍNH VÀ CAM KẾT THUÊ HOẠT ĐỘNG
Cam kết theo hợp đồng thuê hoạt động
Nhóm Công ty hiện đang thuê tài sản theo hợp đồng thuê hoạt động. Vào ngày 30 tháng 6
năm 2026, các khoản tiền thuê tối thiểu trong tương lai theo hợp đồng thuê hoạt động được
trình bày như sau:
VND
Dưới 1 năm 13.136.456.292 30.710.634.977
Từ 1 đến 5 năm 16.556.432.501 13.406.869.277
TỔNG CỘNG 29.692.888.793 44.117.504.254
Nhóm Công ty hiện đang cho thuê tài sản theo hợp đồng thuê hoạt động. Các khoản tiền thuê tối thiểu thu được
trong tương lai được trình bày như sau:
VND
Dưới 1 năm 24.960.401.251 17.071.797.212
Từ 1 đến 5 năm 69.803.851.920 29.283.658.427
Trên 5 năm 48.315.226.772 29.111.825.795
TỔNG CỘNG 143.079.479.943 75.467.281.434
33. SỰ KIỆN SAU NGÀY KẾT THÚC KỲ KẾ TOÁN"""


def doc(text, **more):
    return {"ma": "AAA", "id": "a" * 16, "loai": "bctc", "tieu_de": "BCTC bán niên 2026", "ngay": "2026-08-30", "nguon": "https://x/y.pdf",
            "trang": [text], **more}


def test_both_schedules_are_proposed_in_ty_dong_from_the_period_s_column_when_they_add_up():
    [d] = lease_proposals([doc(NOTE)])
    assert d["tieu_de"] == "BCTC bán niên 2026" and d["left_out"] == [] and d["unclear"] == 0
    assert [(p["kind"], p["values"]) for p in d["proposed"]] == [
        ("lease_pay", {"lt1": "13.136", "1to5": "16.556", "total": "29.693"}),
        ("lease_recv", {"lt1": "24.96", "1to5": "69.804", "gt5": "48.315", "total": "143.079"})]
    assert d["proposed"][0]["pages"] == [1] and d["proposed"][0]["lines"][0].startswith("Dưới 1 năm 13.136.456.292")


def test_a_schedule_without_a_total_or_whose_terms_do_not_add_up_is_left_out_with_why():
    no_total = NOTE.replace("TỔNG CỘNG 29.692.888.793 44.117.504.254\n", "")
    [d] = lease_proposals([doc(no_total)])
    pay = next(x for x in d["left_out"] if x["kind"] == "lease_pay")
    assert pay["reason"] == "bảng không có dòng tổng để đối chiếu"
    ocr = NOTE.replace("16.556.432.501", "16.556.43 2.501")  # OCR split a figure: the line has no amount left that adds up
    [d] = lease_proposals([doc(ocr)])
    assert next(x for x in d["left_out"] if x["kind"] == "lease_pay")["reason"] in (
        "các kỳ hạn không cộng ra tổng (có thể do lỗi nhận dạng chữ)", "có dòng kỳ hạn không đọc được số")


def test_millions_are_read_as_stated_and_a_table_without_a_unit_is_left_out():
    millions = NOTE.replace("VND\nDưới 1 năm 13.136", "(Đơn vị tính: triệu đồng)\nDưới 1 năm 13.136")
    assert lease_proposals([doc(millions)])[0]["proposed"][0]["values"]["lt1"] == "13136456.292"  # 13.136.456.292 triệu
    no_unit = NOTE.replace("VND\n", "")
    assert {x["reason"] for x in lease_proposals([doc(no_unit)])[0]["left_out"]} == {"không thấy đơn vị tính của bảng"}


def test_a_sentence_with_hop_dong_is_not_a_unit_line_and_other_statements_are_skipped():
    assert lease_proposals([doc("29. CÁC KHOẢN CAM KẾT\nKhông có cam kết."), {**doc(NOTE), "loai": "resolutions"}]) == []


def test_a_lead_in_starting_with_cong_ty_is_not_a_total_line():
    note = ("29. CÁC KHOẢN CAM KẾT\nCông ty đang thuê văn phòng; tiền thuê tối thiểu phải trả như sau:\nVND\nDưới 1 năm 1.000.000.000 0\n"
            "Từ 1 đến 5 năm 2.000.000.000 0\nTrên 5 năm 3.000.000.000 0\nCộng 6.000.000.000 0")
    [d] = lease_proposals([doc(note)])
    assert d["proposed"][0]["values"] == {"lt1": "1", "1to5": "2", "gt5": "3", "total": "6"}
