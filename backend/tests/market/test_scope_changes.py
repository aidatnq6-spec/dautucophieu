"""Đổi phạm vi hợp nhất (owner, 26/12/2026): sentences as companies wrote them, OCR slips included."""

import json

from investment_agent.market.scope_changes import scope_changes, stored_scope_changes

POLICY = ("Kết quả của công ty con được hợp nhất cho đến ngày Tập đoàn mất quyền kiểm soát. Khoản đầu tư vào công ty liên kết được hạch toán theo "
          "phương pháp vốn chủ sở hữu kể từ ngày bên được đầu tư trở thành công ty liên kết. Tại ngày 30 tháng 9 năm 2026 không có thay đổi.")
METHOD = ("Lợi nhuận sau thuế 2.729.314 2.901.546 (172.232) -5,9% Từ ngày 1/1/2026, Tập đoàn thay đổi phương phép hợp nhất báo cáo tài chính\nđối với "
          "Công ty Viễn thông (VT), từ hợp nhất toàn bộ sang hợp nhất theo phương pháp vốn chủ sở hữu. Để so sánh, chúng tôi điều chỉnh số "
          "liệu cùng kỳ năm 2025 theo cùng một phương pháp kế toán như năm 2026.")


def report(ngay, *pages, title="Báo cáo tài chính hợp nhất quý 3 năm 2026", loai="bctc", ocr=0):
    return {"ma": "AAA", "id": "0" * 16, "loai": loai, "tieu_de": title, "ngay": ngay, "nguon": "https://x/y.pdf", "trang": list(pages), "ocr": ocr,
            "trang_chua_doc": []}


def only(*pages, ngay="2026-10-28", **kw):
    found = scope_changes([report(ngay, *pages, **kw)])["changes"]
    assert len(found) <= 1
    return found[0] if found else None


def test_a_changed_method_is_quoted_with_its_day_page_and_the_page_on_the_same_basis():
    c = only(POLICY, METHOD, "Biến động do thay đổi phương pháp hợp nhất tại VT từ 1/1/2026 (200)", ocr=3)
    assert c["loai"] == "phuong_phap" and c["ngay"] == "2026-01-01" and c["trang"] == 2 and c["trang_khac"] == [3] and c["cung_phuong_phap"] == 2
    assert c["cau"] == ("Từ ngày 1/1/2026, Tập đoàn thay đổi phương phép hợp nhất báo cáo tài chính đối với Công ty Viễn thông (VT), từ hợp nhất "
                        "toàn bộ sang hợp nhất theo phương pháp vốn chủ sở hữu.")
    assert c["van_ban"] == {"tieu_de": "Báo cáo tài chính hợp nhất quý 3 năm 2026", "ngay": "2026-10-28", "nguon": "https://x/y.pdf", "ocr": True}


def test_the_policy_sentences_every_statement_carries_are_not_a_change():
    assert only(POLICY) is None


def test_a_subsidiary_sold_takes_the_sentence_before_for_its_day():
    c = only("Giá chuyển nhượng là 1.748 VND. Ngày 27 - tháng 3 năm 2026, Công ty đã hoàn thành việc chuyển nhượng.\r\n\r\nTheo đó, Công ty Bánh không còn "
             "là Công ty con của Công ty kể từ ngày này. Số cuối kỳ")
    assert c["loai"] == "ra" and c["ngay"] == "2026-03-27"
    assert c["cau"] == ("Ngày 27 - tháng 3 năm 2026, Công ty đã hoàn thành việc chuyển nhượng. Theo đó, Công ty Bánh không còn là Công ty con của Công ty "
                        "kể từ ngày này.")


def test_a_subsidiary_moved_inside_the_group_stays_in_scope():
    assert only("Ngày 22 tháng 6 năm 2026, bán cho công ty con khác. Theo đó, KDB không còn là công ty con trực tiếp của Công ty.") is None
    assert only("Ngày 16 tháng 3 năm 2026, nhận chuyển nhượng. Theo đó, Công ty Bánh trở thành công ty con trực tiếp của Công ty.") is None


def test_a_holding_cut_to_an_associate_left_the_scope_but_a_new_associate_did_not():
    c = only("Ngày 23 tháng 6 năm 2026, đã bán 2% vốn. Theo đó, tỷ lệ sở hữu giảm từ 50,95% xuống 48,95% và Trưng Mới trở thành Công ty liên kết của "
             "Nhóm Công ty.")
    assert c["loai"] == "ra" and c["ngay"] == "2026-06-23"
    assert only("Ngày 23 tháng 6 năm 2026, đã mua 30% vốn. Theo đó, Trưng Mới trở thành Công ty liên kết của Nhóm Công ty.") is None


def test_a_company_that_joined_reads_the_day_after_the_words():
    c = only("Đến ngày 30 tháng 09 năm 2026 có 12 công ty con. HDS trở thành công ty con của Ngân hàng kể từ ngày 22 tháng 05 năm 2026.")
    assert c["loai"] == "vao" and c["ngay"] == "2026-05-22" and c["cau"].startswith("HDS trở thành")


def test_only_a_day_after_the_start_of_the_quarter_compared_with_counts():
    said = "Chứng khoán TP trở thành công ty con của Ngân hàng kể từ ngày {}."
    assert only(said.format("31 tháng 12 năm 2025"))["ngay"] == "2025-12-31"
    assert only(said.format("17 tháng 1 năm 2025")) is None  # quý 3/2025 already had it for the whole quarter
    assert only(said.format("1 tháng 7 năm 2025")) is None  # from that quarter's first day
    assert only("Từ ngày 1/1/2026, Tập đoàn thay đổi phương pháp hợp nhất đối với VT.", ngay="2027-04-28") is None  # quý 1/2026 is on it too
    assert only("Từ ngày 1/1/2026, Tập đoàn thay đổi phương pháp hợp nhất đối với VT.", ngay="2027-01-28")["ngay"] == "2026-01-01"


def test_a_sentence_without_a_day_is_left_out_and_a_misread_year_is_not_taken_as_the_day():
    assert only("Công ty Mega không còn là công ty con của Tập đoàn.") is None
    c = only("Tại ngày 30 tháng 09 năm 2028, Công ty đã bán hết vốn. Sau khi bán, Mega không còn là công ty con của Tập đoàn.", ocr=1)
    assert c["ngay"] is None and "2028" in c["cau"]


def test_the_newest_statement_that_says_so_is_quoted_and_a_parent_only_one_is_not_read():
    sold = "Tại ngày 30 tháng 6 năm 2026, Công ty Đô thị không còn là công ty con của Tập đoàn."
    out = scope_changes([report("2026-10-30", sold, title="BCTC ME Quy 3.2026"), report("2026-10-30", sold, title="Báo cáo tài chính riêng quý 3"),
                         report("2026-10-29", sold, loai="nghi_quyet"), report("2026-10-28", POLICY), report("2026-08-28", sold)])
    assert out["read"] == 2 and out["doc"]["ngay"] == "2026-10-28" and out["changes"][0]["van_ban"]["ngay"] == "2026-08-28"


def test_the_store_is_read_again_only_when_it_changes(tmp_path):
    assert stored_scope_changes(tmp_path, "AAA") == {"doc": None, "read": 0, "changes": []}
    folder = tmp_path / "filings" / "AAA"
    folder.mkdir(parents=True)
    (folder / "0000000000000001.json").write_text(json.dumps(report("2026-10-28", METHOD)), encoding="utf-8")
    first = stored_scope_changes(tmp_path, "AAA")
    assert first["changes"][0]["loai"] == "phuong_phap" and stored_scope_changes(tmp_path, "AAA") is first
