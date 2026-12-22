"""EPS cùng cơ sở (bài Chỉ số sinh lợi HPG, owner 22/12/2026): this year's basic EPS and the year before as the company restated it, read
from the audited income statement page kept by Ý kiến kiểm toán; taken only when this year's figure is VNDirect's EPS of the year."""
from investment_agent.market.audit_opinions import audited_eps, eps_same_basis

PAGE = "\n".join(["BÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH HỢP NHẤT", "Đơn vị tính: VND",
                  "60 17. Lợi nhuận sau thuế thu nhập doanh nghiệp 1.234.567.890 987.654.321",
                  "70 | 19. Lãi cơ bản trên cổ phiếu 37 1.187 1.428",
                  "71 | 20. Lãi suy giảm trên cổ phiếu 37 4.187 4.428"])


def test_reads_the_two_figures_of_the_basic_eps_line_not_the_diluted_one():
    found = audited_eps(["trang bìa", PAGE])
    assert (found["now"], found["before"], found["page"]) == (1187, 1428, 1)
    assert found["line"] == "70 | 19. Lãi cơ bản trên cổ phiếu 37 1.187 1.428"


def test_takes_the_figures_from_the_next_line_when_the_label_stands_alone_and_reads_a_loss_in_brackets():
    found = audited_eps(["Lãi cơ bản trên cổ phiếu (VND/cổ phiếu)\n(Trình bày lại) 37 (325) 2.589"])
    assert (found["now"], found["before"]) == (-325, 2589)


def test_ocr_accents_are_read_and_note_numbers_with_a_point_are_not_figures():
    assert audited_eps(["70 | 21. Lãi cơ bàn trên cỏ phiều 23.4 554 1.357 ;"])[("now")] == 554
    assert audited_eps(["70 | 21. Lãi cơ bàn trên cỏ phiều 23.4 554 1.357 ;"])["before"] == 1357


def test_nothing_is_guessed_from_a_line_with_one_figure_or_decimal_thousands():
    assert audited_eps(["70 Lãi cơ bản trên cổ phiếu 3.083"])["now"] is None
    assert audited_eps(["70 Lãi cơ bản trên cỏ phiếu 25 0,80 0,75"])["now"] is None
    assert audited_eps(["Không có dòng nào"])["now"] is None


def record(year: str, pages: list[str] | None, trang=(5,)):
    y = {"so_trang_doc": 20}
    if pages is not None:
        y["kqkd"] = {"trang": list(trang)[:len(pages)] or [], "van_ban": pages}
    return {"ma": "AAA", "years": {year: y}}


def test_gives_the_growth_on_the_company_s_own_basis_when_this_year_matches_vndirect():
    out = eps_same_basis(record("2025", [PAGE]), {"2025": "1187", "2024": "1500"})
    assert out["2025"] == {"eps": 1187, "eps_before": 1428, "growth": "-0.1688", "page": 5,
                           "line": "70 | 19. Lãi cơ bản trên cổ phiếu 37 1.187 1.428", "missing": None}


def test_says_why_when_the_page_figure_is_not_vndirect_s_eps():
    out = eps_same_basis(record("2025", [PAGE]), {"2025": "4187"})
    assert out["2025"]["growth"] is None
    assert out["2025"]["missing"] == "EPS đọc trên trang 5 (1.187 đ) khác EPS VNDirect của năm (4.187 đ): có thể chữ OCR mờ, không dùng"


def test_says_why_for_each_other_gap():
    assert eps_same_basis(record("2025", None), {"2025": "1187"}) == {}  # read before the income pages were kept: the next run reads it
    assert eps_same_basis(record("2025", []), {"2025": "1187"})["2025"]["missing"] == "Không thấy trang báo cáo kết quả kinh doanh trong 20 trang đầu"
    assert eps_same_basis(record("2025", ["Lãi cơ bản trên cổ phiếu 3.083"]), {"2025": "3083"})["2025"]["missing"] \
        == "Không đọc được hai số của dòng lãi cơ bản trên cổ phiếu (trang 5)"
    note = eps_same_basis(record("2025", ["Lãi cơ bản trên cổ phiếu 29 3.083"]), {"2025": "3083"})["2025"]  # the note number read as a figure
    assert note["growth"] is None and note["missing"].startswith("EPS đọc trên trang 5 (29 đ) khác EPS VNDirect")
    assert eps_same_basis(record("2025", [PAGE]), {})["2025"]["missing"] == "Chưa có EPS VNDirect của năm 2025 để đối chiếu"
    loss = PAGE.replace("1.187 1.428", "1.187 (40)")
    assert eps_same_basis(record("2025", [loss]), {"2025": "1187", "2024": "-40"})["2025"]["missing"] == "Năm trước lỗ hoặc bằng 0 (−40 đ): không tính tăng trưởng"
    assert eps_same_basis(None, {"2025": "1"}) == {}


def test_the_year_before_on_the_page_must_be_within_three_times_vndirect_s_eps_of_that_year():
    """A bonus issue restates the year before lower, never threefold; OCR has been seen to read it as "1" (22/12/2026)."""
    junk = PAGE.replace("1.187 1.428", "1.187 1")
    row = eps_same_basis(record("2025", [junk]), {"2025": "1187", "2024": "931"})["2025"]
    assert row["growth"] is None
    assert row["missing"] == "EPS năm trước trên trang 5 (1 đ) lệch EPS VNDirect năm 2024 (931 đ) quá 3 lần: có thể chữ OCR mờ, không dùng"
    assert eps_same_basis(record("2025", [PAGE]), {"2025": "1187", "2024": "2000"})["2025"]["growth"] == "-0.1688"  # restated lower: kept
    assert eps_same_basis(record("2025", [PAGE]), {"2025": "1187"})["2025"]["missing"] == "Chưa có EPS VNDirect của năm 2024 để đối chiếu"
