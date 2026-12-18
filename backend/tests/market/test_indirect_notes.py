"""Thuyết minh gián tiếp (owner, 29/11/2026): the notes on commitments, contingencies and related parties, found by their numbered
headings in the statements read on this machine; the accounting-policy mentions and table rows of the same words are not headings."""

from investment_agent.market.indirect_notes import MAX_CHARS, find_sections, indirect_view

POLICY = "2.37 . Các bên liên quan\nCác bên được coi là liên quan nếu ...\nNợ tiềm tàng phải gánh chịu trong hợp nhất kinh doanh ..."
P1 = "31 . CÁC KHOẢN MỤC NGOÀI BẰNG CÂN ĐÔI KẾ TOÁN VÀ CAM KÉT HOẠT ĐỘNG :\nCam kết thuê hoạt động\nDưới 1 năm 724\n5 Các cam kết khác 32.319.442 32.319.442 -"
P2 = ("32. NGHIỆP VỤ VỚI CÁC BỀN LIÊN QUAN\nCông ty mẹ A: bán hàng 120\n"
      "33. SỰ KIỆN PHÁT SINH SAU NGÀY KẾT THÚC KỲ KẾ TOÁN\nKhông có.")
P3 = "32. NGHIỆP VỤ VỚI CÁC BÊN LIÊN QUAN (tiếp theo)\nCông ty con B: mua hàng 40"


def test_numbered_capital_headings_are_found_whatever_ocr_did_to_their_accents():
    s = find_sections([POLICY, P1, P2])
    assert [(x["topic"], x["heading"], x["pages"]) for x in s] == [
        ("commitments", "31 . CÁC KHOẢN MỤC NGOÀI BẰNG CÂN ĐÔI KẾ TOÁN VÀ CAM KÉT HOẠT ĐỘNG :", [2]),
        ("related", "32. NGHIỆP VỤ VỚI CÁC BỀN LIÊN QUAN", [3])]
    assert "Dưới 1 năm 724" in s[0]["text"] and "5 Các cam kết khác 32.319.442" in s[0]["text"]  # a table row stays inside its note
    assert s[1]["text"].endswith("Công ty mẹ A: bán hàng 120") and s[1]["truncated"] is False  # ends at the next note's heading


def test_policy_entries_and_table_rows_are_not_headings():
    assert find_sections([POLICY, "5 Các cam kết khác 32.319.442 32.319.442 -\n1 Bảo lãnh vay vốn 7.329.040 5.051.735"]) == []


def test_a_continued_heading_joins_the_note_on_the_next_page():
    s = find_sections(["32. NGHIỆP VỤ VỚI CÁC BÊN LIÊN QUAN\nCông ty mẹ A: bán hàng 120", P3])
    assert len(s) == 1 and s[0]["pages"] == [1, 2] and "Công ty con B: mua hàng 40" in s[0]["text"]


def test_a_long_note_is_cut_and_says_so():
    s = find_sections(["36. CÁC CAM KẾT VÀ CÁC TÀI SẢN TIỀM TÀNG\n" + "x" * (MAX_CHARS + 500)])
    assert len(s[0]["text"]) == MAX_CHARS and s[0]["truncated"] is True


def test_the_view_takes_the_three_newest_statements_and_names_what_each_lacks():
    docs = [{"ma": "AAA", "id": f"{i:016x}", "loai": "bctc", "tieu_de": f"BCTC {i}", "ngay": f"2026-0{i}-01", "nguon": "https://x/y.pdf",
             "trang": [P2] if i == 4 else [POLICY]} for i in range(1, 5)]
    docs.append({**docs[0], "id": "f" * 16, "loai": "resolutions", "ngay": "2026-09-01"})  # not a statement
    v = indirect_view(sorted(docs, key=lambda d: d["ngay"], reverse=True))
    assert [d["tieu_de"] for d in v["documents"]] == ["BCTC 4", "BCTC 3", "BCTC 2"]
    first = v["documents"][0]
    assert [x["topic"] for x in first["sections"]] == ["related"] and first["missing"] == ["commitments"]
    assert v["documents"][1]["missing"] == ["commitments", "related"] and first["source"] == "https://x/y.pdf"
    assert indirect_view([]) == {"documents": []}


LEGAL = ("30. CÁC CAM KẾT VÀ CÁC KHOẢN NỢ TIỀM TÀNG\nCam kết vốn 1.200 tỷ đồng.\n30.3 Tranh chấp\nTranh chấp với Công ty X theo hợp đồng hợp tác "
         "kinh doanh năm 2008; vụ việc đang được tòa án xem xét.\nCông ty đã thống nhất chi phí bồi thường giải phóng mặt bằng với các bên.\n"
         "Công ty không có vụ kiện tụng nào khác.\nCông ty khởi kiện Ngân hàng Y đòi tiền gửi.\n"
         "34. SỰ KIỆN SAU NGÀY KẾT THÚC KỲ\nKhông có tranh chấp nào.")


def test_disputes_and_lawsuits_are_read_from_the_newest_statement_with_a_commitments_note_owner_11_12_2026():
    from investment_agent.market.indirect_notes import legal_matters
    docs = [{"ma": "AAA", "id": "a" * 16, "loai": "bctc", "tieu_de": "BCTC quý 3", "ngay": "2026-10-30", "trang": [POLICY]},  # no such note
            {"ma": "AAA", "id": "b" * 16, "loai": "bctc", "tieu_de": "BCTC bán niên", "ngay": "2026-08-14", "trang": [P1, LEGAL]},
            {"ma": "AAA", "id": "c" * 16, "loai": "bctc", "tieu_de": "BCTC năm", "ngay": "2026-03-30", "trang": [LEGAL]}]
    out = legal_matters(docs)
    assert out["document"] == {"id": "b" * 16, "tieu_de": "BCTC bán niên", "ngay": "2026-08-14", "pages": [1, 2]}
    assert out["matches"] == ["30.3 Tranh chấp Tranh chấp với Công ty X theo hợp đồng hợp tác kinh doanh năm 2008;",
                              "vụ việc đang được tòa án xem xét.", "Công ty khởi kiện Ngân hàng Y đòi tiền gửi."]
    # land clearance compensation and a denial are not disputes; the next note's text is not read
    assert legal_matters([docs[0]]) == {"document": None, "matches": []}
    quiet = legal_matters([{**docs[1], "trang": [P1]}])
    assert quiet["matches"] == [] and quiet["document"]["tieu_de"] == "BCTC bán niên"


def test_at_most_three_disputes_each_cut_to_three_hundred_characters():
    from investment_agent.market.indirect_notes import legal_matters
    text = "30. CÁC CAM KẾT VÀ NỢ TIỀM TÀNG\n" + "\n".join(f"Tranh chấp số {i} " + "x" * 400 + "." for i in range(5))
    out = legal_matters([{"ma": "AAA", "id": "d" * 16, "loai": "bctc", "tieu_de": "T", "ngay": "2026-01-01", "trang": [text]}])
    assert len(out["matches"]) == 3 and all(len(m) <= 301 and m.endswith("…") for m in out["matches"])


def test_the_board_reads_a_tickers_statements_again_only_when_its_folder_changed(tmp_path):
    from investment_agent.market.filings import FilingStore
    from investment_agent.market.indirect_notes import stored_legal_matters
    store = FilingStore(tmp_path)
    assert stored_legal_matters(tmp_path, "AAA") == {"document": None, "matches": [], "supply": {"document": None, "matches": []}}  # nothing read yet
    store.save({"ma": "AAA", "id": "a" * 16, "loai": "bctc", "tieu_de": "BCTC năm", "ngay": "2026-03-30", "trang": [LEGAL]})
    first = stored_legal_matters(tmp_path, "AAA")
    assert first["document"]["tieu_de"] == "BCTC năm" and len(first["matches"]) == 3
    assert stored_legal_matters(tmp_path, "AAA") is first  # same folder: kept from the last reading
    store.save({"ma": "AAA", "id": "b" * 16, "loai": "bctc", "tieu_de": "BCTC bán niên", "ngay": "2026-08-14", "trang": [P1]})
    assert stored_legal_matters(tmp_path, "AAA")["document"]["tieu_de"] == "BCTC bán niên"


def test_a_long_run_without_full_stops_is_quoted_around_the_dispute_not_from_its_start():
    from investment_agent.market.indirect_notes import legal_matters
    table = "Ngoại tệ các loại " + " ".join(f"USD {i}.000,01" for i in range(60))
    text = f"30. CÁC CAM KẾT VÀ NỢ TIỀM TÀNG\n{table} một số khoản phải thu đã được Tập đoàn khởi kiện ra tòa án nhưng chưa thi hành án"
    [quote] = legal_matters([{"ma": "AAA", "id": "e" * 16, "loai": "bctc", "tieu_de": "T", "ngay": "2026-01-01", "trang": [text]}])["matches"]
    assert quote.startswith("…") and "khởi kiện ra tòa án nhưng chưa thi hành án" in quote and "Ngoại tệ" not in quote


SUPPLY = """19. PHẢI TRẢ KHÁC
VND Số cuối kỳ Số đầu kỳ
Ngắn hạn 777.239.963.753 614.921.072.839
Thư tín dụng trả chậm (*) 680,434,377,359 531.842.704.872
Thù lao Hội đồng Quản trị 71.520.000.000 59.600.000.000
Phải trả bao thanh toán (”) 339.805.199.470. 1.098.227.362.241"""
SUPPLY_POLICY = """Bao thanh toán
Theo các điều khoản thị trường và yêu cầu về thanh khoản, Tập đoàn ký kết các thỏa thuận bao thanh toán với ngân hàng.
.AUPASZSESESOSU mi R 585280. 85"""


def test_supply_chain_financing_is_read_where_its_words_stand_beside_an_amount_owner_18_12_2026():
    """Nợ tài trợ chuỗi cung ứng (CGBA buổi 5 mục 5.5): deferred letters of credit, UPAS and factoring payables booked outside borrowing,
    in the newest stored statement, only on a line that carries an amount: a policy sentence and OCR noise ("AUPASZ") are not one."""
    from investment_agent.market.indirect_notes import supply_finance
    docs = [{"ma": "AAA", "id": "a" * 16, "loai": "bctc", "tieu_de": "BCTC bán niên 2026", "ngay": "2026-08-14", "trang": [P1, SUPPLY_POLICY, SUPPLY]},
            {"ma": "AAA", "id": "b" * 16, "loai": "bctc", "tieu_de": "BCTC năm 2025", "ngay": "2026-03-30", "trang": [SUPPLY]}]
    out = supply_finance(docs)
    assert out["document"] == {"id": "a" * 16, "tieu_de": "BCTC bán niên 2026", "ngay": "2026-08-14", "pages": [3]}
    assert out["matches"] == ["Thư tín dụng trả chậm (*) 680,434,377,359 531.842.704.872",
                              "Phải trả bao thanh toán (”) 339.805.199.470. 1.098.227.362.241"]
    calm = supply_finance([{**docs[0], "trang": [P1, SUPPLY_POLICY]}])
    assert calm["document"]["tieu_de"] == "BCTC bán niên 2026" and calm["matches"] == [] and calm["document"]["pages"] == []
    assert supply_finance([]) == {"document": None, "matches": []}
