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
