"""Cho vay theo thuyết minh BCTC (owner, 29/12/2026): a loan line is taken only when its table adds up to the company's own balance sheet.
Every figure here is made up."""

from investment_agent.market.filings import FilingStore
from investment_agent.market.loan_notes import loan_view, read_loans

ASSETS = "TỔNG CỘNG TÀI SẢN 280 900.000.000.000 800.000.000.000"


def sheet(st="100.000.000.000 70.000.000.000", lt=None, prov=None, extra=""):
    lines = ["130 II. Các khoản phải thu ngắn hạn 300.000.000.000 200.000.000.000",
             f"123 3. Đầu tư nắm giữ đến ngày\nđáo hạn ngắn hạn 5 {st}"]
    if prov:
        lines.append(f"124 4. Dự phòng đầu tư nắm giữ đến ngày\nđáo hạn ngắn hạn 5 {prov}")
    if lt:
        lines.append(f"265 4. Đầu tư nắm giữ đến ngày đáo hạn dài hạn 5 {lt}")
    return "\n".join([*lines, extra, ASSETS])


def pages(front, *notes):
    return ["bìa", front, *["trang trống"] * 6, *notes]


HEAD = "5. ĐẦU TƯ NẮM GIỮ ĐẾN NGÀY ĐÁO HẠN\nNgày 30 tháng 9 năm 2026 Ngày 31 tháng 12 năm 2025\n"


def test_a_table_that_adds_up_gives_both_columns_with_the_page():
    note = HEAD + "Tiền gửi có kỳ hạn 60.000.000.000 50.000.000.000\nCho vay (*) 40.000.000.000 20.000.000.000\nTỔNG CỘNG 100.000.000.000 70.000.000.000"
    r = read_loans(pages(sheet(), note))["ngan"]
    assert (r["cuoi"]["so"], r["dau"]["so"], r["cuoi"]["trang"]) == ("40000000000", "20000000000", 9)
    assert r["cuoi"]["sau_du_phong"] is False and r["thay_doi"] == "20000000000"


def test_one_dong_off_is_not_taken_and_says_why():
    note = HEAD + "Tiền gửi có kỳ hạn 60.000.000.001 50.000.000.000\nCho vay 40.000.000.000 20.000.000.000\nTỔNG CỘNG 100.000.000.000 70.000.000.000"
    r = read_loans(pages(sheet(), note))["ngan"]
    assert r["cuoi"] == {"ly_do": "khong_khop"} and r["dau"]["so"] == "20000000000" and r["thay_doi"] is None


def test_a_total_the_ocr_broke_is_replaced_by_the_balance_sheet():
    note = HEAD + "Tiền gửi có kỳ hạn 60.000.000.000 50.000.000.000\nCho vay 40.000.000.000 20.000.000.000\nTỔNG CỘNG —:1O0.0"
    assert read_loans(pages(sheet(), note))["ngan"]["cuoi"]["so"] == "40000000000"


def test_the_total_may_head_the_table():
    note = HEAD + ("Ngắn hạn 100.000.000.000 70.000.000.000\nTiền gửi 60.000.000.000 50.000.000.000\nCho vay 40.000.000.000 20.000.000.000\n"
                   "Dài hạn 9.000.000.000 8.000.000.000\nTrái phiếu 6.000.000.000 8.000.000.000\nCho vay 3.000.000.000 -")
    r = read_loans(pages(sheet(lt="9.000.000.000 8.000.000.000"), note))
    assert r["ngan"]["cuoi"]["so"] == "40000000000"
    assert r["dai"]["cuoi"]["so"] == "3000000000"
    assert r["dai"]["dau"]["so"] == "0" and r["dai"]["dau"]["gach"] is True  # the company printed "-", which is not a missing line


def test_several_loan_lines_are_added_and_listed_and_interest_is_not():
    note = HEAD + ("Tiền gửi 30.000.000.000 30.000.000.000\nPhải thu cho vay ngắn hạn bên liên\nquan (Thuyết minh số 28) 25.000.000.000 10.000.000.000\n"
                   "Phải thu cho vay ngắn hạn khác 40.000.000.000 25.000.000.000\nLãi cho vay 5.000.000.000 5.000.000.000\nTỔNG CỘNG 100.000.000.000 70.000.000.000")
    c = read_loans(pages(sheet(), note))["ngan"]["cuoi"]
    assert c["so"] == "65000000000" and [d["so"] for d in c["dong"]] == ["25000000000", "40000000000"]


SIX = ("Tiền gửi 60.000.000.00{e} 60.000.000.000 - 50.000.000.000 50.000.000.000 -\n"
       "Cho vay 40.000.000.000 38.000.000.000 (2.000.000.000) 20.000.000.000 20.000.000.000 -\n"
       "TỔNG CỘNG 100.000.000.000 98.000.000.000 (2.000.000.000) 70.000.000.000 70.000.000.000 -")


def test_six_columns_and_the_recoverable_column_when_the_cost_column_is_misread():
    front = sheet(prov="(2.000.000.000) -")
    r = read_loans(pages(front, HEAD + SIX.format(e=0)))["ngan"]
    assert (r["cuoi"]["so"], r["dau"]["so"], r["cuoi"]["sau_du_phong"]) == ("40000000000", "20000000000", False)
    r = read_loans(pages(front, HEAD + SIX.format(e=2)))["ngan"]
    assert (r["cuoi"]["so"], r["cuoi"]["sau_du_phong"]) == ("38000000000", True)
    assert r["thay_doi"] is None  # after the provision against before it is not a change


def test_the_provision_column_may_come_before_the_recoverable_one():
    note = HEAD + ("Trái phiếu 2.000.000.000 (2.000.000.000) - 2.000.000.000 - 2.000.000.000\n"
                   "Tiền gửi 58.000.000.007 - 58.000.000.000 48.000.000.000 - 48.000.000.000\nCho vay 40.000.000.000 - 40.000.000.000 20.000.000.000 - 20.000.000.000")
    r = read_loans(pages(sheet(prov="(2.000.000.000) -"), note))["ngan"]
    assert (r["cuoi"]["so"], r["cuoi"]["sau_du_phong"]) == ("40000000000", True)


def test_a_line_under_trong_do_or_for_related_parties_alone_is_not_the_loans():
    note = HEAD + ("Tiền gửi 60.000.000.000 50.000.000.000\nKhoản khác 35.000.000.000 20.000.000.000\nTỷ lệ khác 5.000.000.000 -\n"
                   "TỔNG CỘNG 100.000.000.000 70.000.000.000\nTrong đó:\nCho vay các bên liên quan 5.000.000.000 -")
    assert read_loans(pages(sheet(), note))["ngan"]["cuoi"] == {"ly_do": "ben_lien_quan"}
    note = HEAD + ("Tiền gửi 60.000.000.000 50.000.000.000\nCho vay 40.000.000.000 20.000.000.000\nCông ty A 35.000.000.000 -\nKhác 5.000.000.000 20.000.000.000\n"
                   "100.000.000.000 70.000.000.000\nTrong đó:\nCho vay ngắn hạn các bên liên quan 5.000.000.000 -")
    assert read_loans(pages(sheet(), note))["ngan"]["cuoi"]["so"] == "40000000000"


def test_no_loan_line_is_said_as_such_never_as_zero():
    note = HEAD + "Tiền gửi có kỳ hạn 100.000.000.000 70.000.000.000\nCộng 100.000.000.000 70.000.000.000"
    r = read_loans(pages(sheet(), note))
    assert r["ngan"]["cuoi"] == {"ly_do": "khong_thay"} and r["dai"]["cuoi"] == {"ly_do": "khong_dong"}


def test_the_old_form_and_a_statement_in_million_dong():
    old = sheet(extra="135 5. Phải thu về cho vay ngắn hạn 8 30.000.000.000 20.000.000.000\n131 1. Phải thu ngắn hạn của khách hàng 9.000.000.000 8.000.000.000")
    assert read_loans(pages(old, HEAD))["ngan"]["cuoi"] == {"ly_do": "mau_cu"}
    front = ("Đơn vị tính: Triệu VND\n123 2. Đầu tư nắm giữ đến ngày đáo hạn\nngắn hạn 100.000 70.000\n131 Phải thu 5.000 4.000\nTỔNG CỘNG TÀI SẢN 900.000 800.000")
    note = HEAD + "- Tiền gửi 60.000 50.000\n- Cho vay 30.000 15.000\n- Cho vay khác 10.000 5.000\nTỔNG CỘNG 100.000 70.000"
    assert read_loans(pages(front, note))["ngan"]["cuoi"]["so"] == "40000000000"


def save(tmp_path, title, day, body, doc):
    FilingStore(tmp_path / "filings").save({"ma": "AAA", "id": doc * 16, "loai": "bctc", "tieu_de": title, "ngay": day, "nguon": "https://x/" + doc,
                                            "lay_luc": day, "trang": body})


GOOD = pages(sheet(), HEAD + "Tiền gửi 60.000.000.000 50.000.000.000\nCho vay 40.000.000.000 20.000.000.000\nCộng 100.000.000.000 70.000.000.000")
GAP = pages(sheet(), HEAD + "Tiền gửi 100.000.000.000 70.000.000.000")


def test_the_view_prefers_the_reviewed_statement_and_falls_back_said_so(tmp_path):
    assert loan_view(tmp_path, "AAA")["thieu"] is True
    save(tmp_path, "Báo cáo tài chính hợp nhất quý 2 năm 2026", "2026-07-30", GOOD, "a")
    save(tmp_path, "Báo cáo tài chính hợp nhất quý 2 năm 2026 (đã soát xét)", "2026-08-28", GAP, "b")
    save(tmp_path, "Báo cáo tài chính công ty mẹ quý 3 năm 2026", "2026-10-30", GOOD, "c")
    save(tmp_path, "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "2026-04-02", GOOD, "d")
    view = loan_view(tmp_path, "AAA")
    assert [k["ky"] for k in view["ky"]] == ["Quý 2/2026"]  # no parent-only statement, nothing before 2026
    row = view["ky"][0]
    assert row["nguon"] == "https://x/a" and row["thay_ban_soat_xet"] is True and row["ngan"]["cuoi"]["so"] == "40000000000"
    save(tmp_path, "Báo cáo tài chính hợp nhất bán niên năm 2026 (đã soát xét)", "2026-08-29", GOOD, "e")
    row = loan_view(tmp_path, "AAA")["ky"][0]
    assert row["nguon"] == "https://x/e" and row["thay_ban_soat_xet"] is False


# What the stored statements showed on 29/12/2026, each with made-up figures.
TABLE = "Tiền gửi 60.000.000.000 50.000.000.000\nCho vay 40.000.000.000 20.000.000.000\nTỔNG CỘNG 100.000.000.000 70.000.000.000"


def test_a_code_is_never_read_inside_an_amount():
    front = "3 Đầutưnắm giữ đến ngàyđáohạn 123 5 100,000,265,000 70,000,262,000\n131 Phải thu 1.000.000.000 1.000.000.000\n" + ASSETS
    note = HEAD + "Tiền gửi 60,000,265,000 50,000,262,000\nCho vay 40,000,000,000 20,000,000,000"
    assert read_loans(pages(front, note))["ngan"]["cuoi"]["so"] == "40000000000"


def test_a_long_term_line_known_only_by_its_code_on_the_second_row():
    front = sheet(extra="2. Đầu tư nắm giữ đến ngày\nđáo hạn 265 5 9.000.000.000 8.000.000.000")
    r = read_loans(pages(front, HEAD + TABLE + "\nDài hạn\nCho vay 9.000.000.000 8.000.000.000"))
    assert r["dai"]["cuoi"]["so"] == "9000000000" and r["ngan"]["cuoi"]["so"] == "40000000000"


def test_a_label_that_ends_after_its_figures():
    front = "123 Đầu tư nắm giữ đến ngày 100.000.000.000 70.000.000.000\nđáo hạn ngắn hạn\n131 Phải thu 1.000.000.000 1.000.000.000\n" + ASSETS
    assert read_loans(pages(front, HEAD + TABLE))["ngan"]["cuoi"]["so"] == "40000000000"


def test_a_company_name_is_not_a_total_and_trong_do_inside_the_table_is_not_after_it():
    note = HEAD + ("Tiền và tương đương tiền 7.000.000.000 6.000.000.000\nCỘNG 7.000.000.000 6.000.000.000\n"
                   "Tiền gửi 60.000.000.000 50.000.000.000\nTrong đó:\n- Ngân hàng A 60.000.000.000 50.000.000.000\nCho vay (*) 40.000.000.000 20.000.000.000\n"
                   "- Công ty Cổ phần B 40.000.000.000 20.000.000.000")
    assert read_loans(pages(sheet(), note))["ngan"]["cuoi"]["so"] == "40000000000"


def test_the_words_phai_thu_ve_cho_vay_ngan_han_elsewhere_on_the_page_do_not_hide_the_note():
    note = HEAD + TABLE + "\nDự phòng phải thu về cho vay ngắn hạn (1.000.000.000) (1.000.000.000)"
    assert read_loans(pages(sheet(), note))["ngan"]["cuoi"]["so"] == "40000000000"


def test_the_liquidity_table_and_the_table_of_restated_lines_are_not_the_note():
    risk = "Đầu tư nắm giữ đến ngày đáo hạn\nTừ 1 năm trở xuống Trên 1 năm đến 5 năm Trên 5 năm\nCác khoản cho vay 100.000.000.000 70.000.000.000"
    assert read_loans(pages(sheet(), risk))["ngan"]["cuoi"] == {"ly_do": "khong_thay"}
    moved = "Phân loại lại: Đầu tư nắm giữ đến ngày đáo hạn 50.000.000.000 20.000.000.000 70.000.000.000\nPhải thu về cho vay ngắn hạn 20.000.000.000 (20.000.000.000) -"
    assert read_loans(pages(sheet(), moved))["ngan"]["cuoi"] == {"ly_do": "khong_thay"}


def test_a_balance_sheet_line_printed_as_a_dash_is_said_as_such():
    r = read_loans(pages(sheet(lt="- 8.000.000.000"), HEAD + TABLE + "\nDài hạn\nCho vay - 8.000.000.000"))["dai"]
    assert r["cuoi"] == {"ly_do": "dong_gach"} and r["dau"]["so"] == "8000000000"


def test_one_merged_number_does_not_turn_million_dong_into_dong():
    front = ("Đơn vị tính: Triệu VND\n123 2. Đầu tư nắm giữ đến ngày đáo hạn\nngắn hạn 100.000 70.000\n131 Phải thu 5.000 4.000\n"
             "132 Trả trước 6.000.000.5.000.000\nTỔNG CỘNG TÀI SẢN 900.000 800.000").replace("6.000.000.5.000.000", "60.000.005.000.000")
    note = HEAD + "- Tiền gửi 60.000 50.000\n- Cho vay 40.000 20.000\nTỔNG CỘNG 100.000 70.000"
    assert read_loans(pages(front, note))["ngan"]["cuoi"]["so"] == "40000000000"


def test_a_loan_wholly_provided_for_is_still_the_loan_at_cost():
    note = HEAD + ("Tiền gửi 60.000.000.000 60.000.000.000 - 50.000.000.000 50.000.000.000 -\n"
                   "Các khoản cho vay 40.000.000.000 - (40.000.000.000) 20.000.000.000 - (20.000.000.000)")
    r = read_loans(pages(sheet(), note))["ngan"]
    assert (r["cuoi"]["so"], r["dau"]["so"]) == ("40000000000", "20000000000")


def test_an_interest_rate_does_not_make_the_page_a_liquidity_table():
    note = HEAD + TABLE + "\nLãi suất từ 3% đến 5%/năm, trên 5%/năm"
    assert read_loans(pages(sheet(), note))["ngan"]["cuoi"]["so"] == "40000000000"


def test_a_restated_line_whose_figure_the_ocr_misread_is_still_not_a_loan_line():
    moved = ("Đầu tư nắm giữ đến ngày đáo hạn 54.000.000.000 16.000.000.000 70.000.000.000\nPhải thu ngắn hạn khác 5.000.000.000 1.000.000.000\n"
             "Phải thu về cho vay ngắn hạn 18.000.000.000. (16.000.000.000) -")
    assert read_loans(pages(sheet(), moved))["ngan"]["cuoi"] == {"ly_do": "khong_thay"}


def test_the_next_note_on_the_page_and_a_statement_in_thousand_dong():
    note = HEAD + TABLE + "\n3. Phải thu ngắn hạn khác\nTạm ứng 1.000.000.000 1.000.000.000"
    assert read_loans(pages(sheet(), note))["ngan"]["cuoi"]["so"] == "40000000000"
    front = "Ngàn VND\n123 3. Đầu tư nắm giữ đến ngày đáo hạn 100.000.000 70.000.000\n131 Phải thu 5.000.000 4.000.000\nTỔNG CỘNG TÀI SẢN 900.000.000 800.000.000"
    note = HEAD + "Tiền gửi 60.000.000 50.000.000\nCho vay 40.000.000 20.000.000"
    assert read_loans(pages(front, note))["ngan"]["cuoi"]["so"] == "40000000000"


def test_a_heading_without_figures_does_not_take_its_first_borrower_for_the_whole():
    note = HEAD + ("Tiền gửi 60.000.000.000 50.000.000.000\nCho vay bên thứ ba (iii)\nCông ty Cổ phần A 25.000.000.000 20.000.000.000\n"
                   "Ông B 15.000.000.000 -\n100.000.000.000 70.000.000.000")
    assert read_loans(pages(sheet(), note))["ngan"]["cuoi"] == {"ly_do": "khong_khop"}


def test_the_label_is_kept_without_the_marks_the_ocr_leaves():
    note = HEAD + "Tiền gửi 60.000.000.000 50.000.000.000\n+ Cho vay (**) 40.000.000.000 20.000.000.000 . »"
    assert read_loans(pages(sheet(), note))["ngan"]["cuoi"]["dong"][0]["nhan"] == "Cho vay"


def test_a_label_that_goes_on_in_brackets_and_a_loan_heading_left_without_figures():
    lines = ("Tiền gửi 35.000.000.000 45.000.000.000\nPhải thu cho vay ngắn hạn bên liên quan\n{} 25.000.000.000 5.000.000.000\n"
             "Phải thu cho vay ngắn hạn khác 40.000.000.000 20.000.000.000\nTỔNG CỘNG 100.000.000.000 70.000.000.000")
    assert read_loans(pages(sheet(), HEAD + lines.format("(Thuyết minh số 28)")))["ngan"]["cuoi"]["so"] == "65000000000"
    # whose figures these are is not known: the other loan line alone would be too little, and the sum would still fit
    assert read_loans(pages(sheet(), HEAD + lines.format("Công ty Cổ phần A")))["ngan"]["cuoi"] == {"ly_do": "khong_khop"}


def _tool(tmp_path, quarters=(1,), record=None):
    import json
    from investment_agent.public_tools import PublicData
    (tmp_path / "statements").mkdir()
    lines = {"total_assets": "900000000000", "current_assets": "500000000000", "noncurrent_assets": "400000000000"}
    (tmp_path / "statements" / "FPT.json").write_text(json.dumps(record or {"symbol": "FPT", "years": {"2025": lines}}), encoding="utf-8")
    note = HEAD + "Tiền gửi 60.000.000.000 50.000.000.000\nCho vay bên khác 40.000.000.000 20.000.000.000"
    for q in quarters:
        FilingStore(tmp_path / "filings").save({"ma": "FPT", "id": f"{q}" * 16, "loai": "bctc", "tieu_de": f"Báo cáo tài chính hợp nhất quý {q % 4 + 1} năm {2026 + q // 4}",
                                                "ngay": f"{2026 + q // 4}-0{q % 4 + 5}-01", "nguon": f"https://x/{q}", "trang": pages(sheet(), note)})
    return PublicData(tmp_path).can_doi_ke_toan("FPT")


def test_the_public_tool_tells_the_loans_with_their_page_and_a_gap_in_words(tmp_path):
    got = _tool(tmp_path)["cho_vay_thuyet_minh"]
    row = got["ky"][0]
    assert got["thieu"] is False and (row["ky"], row["nguon"]) == ("Quý 2/2026", "https://x/1")
    assert row["ngan_han"]["cuoi_ky"] == {"so": "40000000000", "sau_du_phong": False, "gach": False, "trang": 9, "dong": [{"nhan": "Cho vay bên khác", "so": "40000000000"}]}
    assert row["ngan_han"]["dau_nam"]["so"] == "20000000000" and row["ngan_han"]["thay_doi"] == "20000000000"
    gap = row["dai_han"]["cuoi_ky"]
    assert set(gap) == {"thieu", "ly_do"} and gap["thieu"] is True and "dòng 265" in gap["ly_do"]
    assert "không nối" in got["luu_y"]


def test_the_public_tool_says_when_no_statement_from_2026_is_stored(tmp_path):
    got = _tool(tmp_path, quarters=())["cho_vay_thuyet_minh"]
    assert set(got) == {"thieu", "ly_do"} and "2026" in got["ly_do"]


def test_the_public_tool_keeps_the_four_newest_periods(tmp_path):
    got = _tool(tmp_path, quarters=(0, 1, 2, 3, 4))["cho_vay_thuyet_minh"]
    assert [k["ky"] for k in got["ky"]] == ["Quý 1/2027", "Quý 4/2026", "Quý 3/2026", "Quý 2/2026"]


def test_every_reason_the_reader_gives_has_its_words():
    from investment_agent.market import loan_notes
    assert set(loan_notes.WHY) == {"mau_cu", "khong_dong", "dong_gach", "khong_thay", "ben_lien_quan", "khong_khop"}
    assert all("{" not in loan_notes.why(r, side) for r in loan_notes.WHY for side in ("ngan", "dai"))
