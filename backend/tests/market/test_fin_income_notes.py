"""Thuyết minh doanh thu tài chính từ kho toàn văn BCTC (owner, 23/12/2026): a year whose Vietcap notes do not add up to VNDirect's
financial income takes its deposit and loan interest, dividends and bond interest from the audited statement's own note, when that note's
total is VNDirect's and either its lines add up to it or the lines needed equal Vietcap's."""

from decimal import Decimal

from investment_agent.market.fin_income_notes import fin_income_received, stored_fin_received
from investment_agent.market.statement_text import _path, _write

POLICY = ("2.20 Doanh thu hoạt động tài chính\n"
          "Doanh thu phát sinh từ tiền lãi, cổ tức, lợi nhuận được chia và các khoản doanh thu hoạt động tài chính khác được ghi\n"
          "nhận khi thỏa mãn đồng thời hai điều kiện sau:\n")
NOTE = ("CÔNG TY CỔ PHẦN AAA\n"
        "[ 27DOANH THU HOẠT ĐỘNG TÀI CHÍNH\n"
        "2025 2024\n"
        "L VND VND |\n"
        "Lãi chênh lệch tỷ giá hồi đoái đã thực hiện 103.649.737.503 311.772.918.668\n"
        "L Lãi tiền gửi, trái phiều và cho vay 100.305.072.927 28.351.807.999\n"
        "Tiên lãi thanh toán chậm 9.693.831.336 -\n"
        "Lãi thuân do đánh giá lại các khoản có\n"
        "gôc ngoại tệ cuôi năm 124.966.378 -\n"
        "Cổ tức, lợi nhuận được chia 200.000.000 100.000.000\n"
        "Khác 188.823.287 391.902.888\n"
        "L 214.162.431.431 340.616.629.555\n"
        "41\n")
TOTAL_2025, TOTAL_2024 = Decimal("214162431431"), Decimal("340616629555")


def test_the_note_lines_adding_up_to_vndirect_give_interest_and_dividends_owner_23_12_2026():
    got = fin_income_received([POLICY, "trang khác", NOTE], TOTAL_2025, column=1, vietcap=None)
    # deposit, bond and loan interest 100.305.072.927 and dividends 200.000.000; late payment interest is not interest on a deposit or a loan
    assert got == {"received": "100505072927", "trang": 3, "cach": "cong"}
    assert fin_income_received([NOTE], TOTAL_2024, column=2, vietcap=None) == {"received": "28451807999", "trang": 1, "cach": "cong"}


def test_a_misread_line_elsewhere_is_taken_when_the_lines_needed_equal_vietcap_owner_23_12_2026():
    misread = NOTE.replace("103.649.737.503", "103.849.737.503")  # the scan read a 6 as an 8: the lines no longer add up
    assert fin_income_received([misread], TOTAL_2025, column=1, vietcap=None) is None
    assert fin_income_received([misread], TOTAL_2025, column=1, vietcap=Decimal("100505072927")) == {
        "received": "100505072927", "trang": 1, "cach": "vietcap"}
    # neither the lines taken nor the total less the others (100.305.072.927 here) is Vietcap's
    assert fin_income_received([misread], TOTAL_2025, column=1, vietcap=Decimal("100405072927")) is None


def test_a_total_other_than_vndirect_is_not_taken_owner_23_12_2026():
    assert fin_income_received([NOTE], TOTAL_2025 + 1, column=1, vietcap=None) is None
    assert fin_income_received([POLICY], TOTAL_2025, column=1, vietcap=None) is None


def test_a_scan_with_a_spelled_total_margin_marks_and_trailing_marks_is_read_owner_23_12_2026():
    scan = ("22.2. Doanh thu hoạt động tài chính\n"
            "VND\n"
            "Năm nay Năm trước\n"
            "Chiết khẩu thanh toán 74.329.439.769 54.964.757.313\n"
            "Lãi trái phiều 50.304.410.580 43.732.408.363 4\n"
            "ĩ Cả tức, lợi nhuận được chia 7.648.350.900 - 5;\n"
            "Lãi từ cho vay và tiền gửi ngân hàng 6.469.331.683 2.636.097.611\n"
            "TÓNG CỘNG 138.751.532.932 101.333.263.287 $\n")
    assert fin_income_received([scan], Decimal("138751532932"), column=1, vietcap=None) == {
        "received": "64422093163", "trang": 1, "cach": "cong"}


def test_the_store_gives_the_year_from_its_own_file_or_the_prior_column_of_the_next_owner_23_12_2026(tmp_path):
    _write(_path(tmp_path, "AAA", "2025"), {"ma": "AAA", "nam": "2025", "trang": ["bìa", NOTE]})
    assert stored_fin_received(tmp_path, "AAA", "2025", str(TOTAL_2025), None) == {
        "received": "100505072927", "nam": "2025", "trang": 2, "cach": "cong"}
    assert stored_fin_received(tmp_path, "AAA", "2024", str(TOTAL_2024), None) == {
        "received": "28451807999", "nam": "2025", "trang": 2, "cach": "cong"}
    assert stored_fin_received(tmp_path, "AAA", "2023", "1", None) is None
    assert stored_fin_received(tmp_path, "BBB", "2025", str(TOTAL_2025), None) is None


def test_only_a_year_ending_on_31_12_reads_the_note_as_vndirects_year_owner_23_12_2026(tmp_path):
    """VNDirect's year is the calendar year: a company whose own year ends in June has a note for another twelve months."""
    from investment_agent.market.fin_income_notes import text_note_for
    _write(_path(tmp_path, "AAA", "2025"), {"ma": "AAA", "nam": "2025", "trang": ["cho năm tài chính kết thúc ngày 31/12/2025", NOTE]})
    _write(_path(tmp_path, "BBB", "2025"), {"ma": "BBB", "nam": "2025", "trang": ["cho năm tài chính kết thúc ngày 30/06/2025", NOTE]})
    assert text_note_for(tmp_path, "AAA")("2025", str(TOTAL_2025), None)["received"] == "100505072927"
    assert text_note_for(tmp_path, "BBB") is None
    assert text_note_for(tmp_path, "CCC") is None


def test_the_years_wanted_are_those_whose_financial_income_notes_were_left_out_owner_23_12_2026(tmp_path):
    import json
    from investment_agent.market.fin_income_notes import wanted_years
    (tmp_path / "fundamentals").mkdir()
    for ma, off in (("AAA", {"2022": {"fin": {}}, "2021": {"cash": {}}, "2019": {"fin": {}, "cash": {}}}), ("BBB", {"2024": {"fin": {}}}),
                    ("CCC", {})):
        (tmp_path / "fundamentals" / f"{ma}.json").write_text(json.dumps({"symbol": ma, "notes_years_off": off}), encoding="utf-8")
    _write(_path(tmp_path, "AAA", "2025"), {"ma": "AAA", "nam": "2025", "trang": ["cho năm tài chính kết thúc ngày 31/12/2025"]})
    _write(_path(tmp_path, "BBB", "2025"), {"ma": "BBB", "nam": "2025", "trang": ["cho năm tài chính kết thúc ngày 30/06/2025"]})
    assert wanted_years(tmp_path, ["AAA", "BBB", "CCC", "DDD"]) == {"AAA": ["2022", "2019"]}


def test_a_scan_mark_above_the_total_and_a_dot_lost_mid_number_still_read_owner_23_12_2026():
    scan = ("Doanh thu hoạt động tài chính\n"
            "Năm 2023 Năm 2022\n"
            "VND VND\n"
            "- Lãi tiền gửi, tiễn cho vay 949.266770,492 652.825.822.032\n"
            "- Cả tức, lợi nhuận được chia 221.965.526 28.303.738.647 >\n"
            "kh |\n"
            "- Lãi chênh lệch tỷ giá 141.407.131.745 187.867.412.128 H\n"
            "tờ —;ÁoII.....//ẩẮứA.. .I\n"
            "Tổng 1.090.895.867.763 868.996.972.807\n"
            "6.ñ Chi phí hoạt động tài chính\n"
            "- Lãi tiễn vay 477.578.421.406 490.848.598.668\n"
            "Tổng 477.578.421.406 490.848.598.668\n")
    assert fin_income_received([scan], Decimal("1090895867763"), column=1, vietcap=None) == {
        "received": "949488736018", "trang": 1, "cach": "cong"}


def test_a_table_whose_total_the_scan_lost_ends_at_the_next_note_and_must_add_up_to_vndirect_owner_23_12_2026():
    scan = ("DOANH THU HOẠT ĐỘNG TÀI CHÍNH\n"
            "Năm 2019 Năm 2018\n"
            "Lãi tiền gửi ngân hàng 100.478352.693 52.949.395.983\n"
            "| Cỏ tức, lợi nhuận được chia 78.908.504.000 84.107.368.000\n"
            "Lãi chênh lệch tỷ giá phát sinh trong năm 2.338.525.070 8.204.729.110\n"
            "=/—7— .⁄4\n"
            "ï Trong đó: Doanh thu hoạt động tài chính đối với các bên liên quan 78.848.400.000 84.105.116.000 le\n"
            "| 28 .CHIPHÍ TÀI CHÍNH À\n"
            "Lãi tiền vay 30.277301.665 27.769.064.729\n"
            "H 48.007.372.591 40.822.702.381\n")
    assert fin_income_received([scan], Decimal("181725381763"), column=1, vietcap=None) == {
        "received": "179386856693", "trang": 1, "cach": "cong"}
    assert fin_income_received([scan], Decimal("181725381764"), column=1, vietcap=None) is None


def test_a_total_with_a_mark_after_it_and_a_next_note_written_without_spaces_end_the_table_owner_23_12_2026():
    scan = ("Doanh thu hoạt động tài chính: Năm 2021 Năm 2020\n"
            "| \" -Lãitiển gửi tiềncho vay 694.264.969.436 806.105.238.807\n"
            ".H - Lãi bán các khoản đầu tư 4.240.010.000 2.056.043.625.594\n"
            "| Œ - Cổ tức, lợi nhuận được chia 13.178.093.369 19.319.823.859\n"
            "” Cộng mm 711.683.072.805 2.881.468.688.260\n"
            "„ 06.Chiphítàichính Năm 2021 Năm 2020\n"
            "| LỤ - Lãi tiền vay 607.999.588.765 726.129.832.902\n"
            "Cộng 607.999.588.765 726.129.832.902\n")
    assert fin_income_received([scan], Decimal("2881468688260"), column=2, vietcap=None) == {
        "received": "825425062666", "trang": 1, "cach": "cong"}


def test_a_dot_read_as_a_space_or_a_one_read_as_a_bracket_is_mended_where_only_one_reading_fits_owner_23_12_2026():
    scan = ("DOANH THỦ HOẠT ĐỘNG TÀI CHÍNH tế\n"
            "Năm 2025 Năm 2024”\n"
            "Lãi tiễn gửi, tiền cho vay 870.409 052.535 762415.426.251\n"
            "Ì Cả tức, lợi nhuận được chia © 73.660.895.239 25.524.693.650\n"
            "Lãi tiền gửi 1.174.014.604.67]1 868.300.140.631\n"
            "2.118.084.552.445 1.656.240.260.532\n")
    assert fin_income_received([scan], Decimal("2118084552445"), column=1, vietcap=None) == {
        "received": "2118084552445", "trang": 1, "cach": "cong"}


def test_a_split_number_with_two_readings_is_left_as_scanned_owner_25_12_2026():
    from investment_agent.market.fin_income_notes import _mend
    assert _mend("Lãi 870.409 052.535 762.426.251") == "Lãi 870.409.052.535 762.426.251"  # no number starts with a 0
    assert _mend("Lãi 870.409 152.535 762.426.251") == "Lãi 870.409 152.535 762.426.251"  # 152.535 may belong to either column
    assert _mend("Lãi 100.200.300 400.500.600") == "Lãi 100.200.300 400.500.600"  # two columns, nothing to mend
    assert _mend("Lãi 604.67]1 868.30]") == "Lãi 604.671 868.301"
    assert _mend("Lãi trả chậm ] 18.342.182.245 9.593.531.723 G") == "Lãi trả chậm ] 18.342.182.245 9.593.531.723 G"


# --- 25/12/2026: owner chose A + B + D of the years still unread ---
def test_a_line_of_dashes_only_is_not_the_total_owner_25_12_2026():
    scan = ("Doanh thu hoạt động tài chính: Năm 2021 Năm 2020\n"
            "Lãi tiền gửi, cho vay 694.264.969.436 806.105.238.807\n"
            "_p . -\n"
            "Doanh thu hoạt động tài chính khác 7.524.549.665 39.002.252.471\n"
            "” Cộng mm 701.789.519.101 845.107.491.278\n")
    assert fin_income_received([scan], Decimal("845107491278"), column=2, vietcap=None) == {
        "received": "806105238807", "trang": 1, "cach": "cong"}


def test_a_line_with_one_figure_goes_to_the_year_whose_lines_then_add_up_owner_25_12_2026():
    scan = ("DOANH THU HOẠT ĐỘNG TÀI CHÍNH\n"
            "Năm nay Năm trước\n"
            "Lãi giao dịch chuyển nhượng cổ phần 250.460.853.908\n"
            "Lãi tiền gửi ngân hàng, cho vay 169.372.670.861 61.000.000.000\n"
            "Khác 171.954.697 1.000.000\n"
            "TỔNG CỘNG 169.544.625.558 311.461.853.908\n")
    assert fin_income_received([scan], Decimal("169544625558"), column=1, vietcap=None) == {
        "received": "169372670861", "trang": 1, "cach": "cong"}
    assert fin_income_received([scan], Decimal("311461853908"), column=2, vietcap=None) == {
        "received": "61000000000", "trang": 1, "cach": "cong"}


def test_a_total_under_a_line_of_scan_marks_is_the_total_when_it_is_vndirects_owner_25_12_2026():
    scan = ("DOANH THU HOẠT ĐỘNG TÀI CHÍNH\n"
            "Lãi tiền gửi ngân hàng 104.593.047.105 116.676.951.207\n"
            "Cổ tức, lợi nhuận được chia 65.3704461269 64.645.513.600 4\n"
            "Lãi chênh lệch tỷ giá 10.167.861.110 7.089.888.980\n"
            "— —mmtkréééftmtfm—mt\n"
            "180.131.369.484  188.412.353.787 $\n"
            "Trong đó: các bên liên quan 65.369.886.569 64.881.040.000\n")
    assert fin_income_received([scan], Decimal("188412353787"), column=2, vietcap=None) == {
        "received": "181322464807", "trang": 1, "cach": "cong"}
    # this year's dividends were misread: VNDirect's total less the other lines is Vietcap's interest and dividends, to the đồng
    assert fin_income_received([scan], Decimal("180131369484"), column=1, vietcap=Decimal("169963508374")) == {
        "received": "169963508374", "trang": 1, "cach": "vietcap"}
    assert fin_income_received([scan], Decimal("180131369484"), column=1, vietcap=Decimal("169963508375")) is None
    assert fin_income_received([scan], Decimal("180131369484"), column=1, vietcap=None) is None


def test_the_rest_of_the_total_is_vietcaps_only_where_the_table_has_an_interest_or_dividend_line_owner_25_12_2026():
    scan = ("DOANH THU HOẠT ĐỘNG TÀI CHÍNH\n"
            "Lãi chênh lệch tỷ giá 10.000.000 7.000.000\n"
            "Khác 5.000.000 4.000.000\n"
            "Cộng 20.000.000 11.000.000\n")
    assert fin_income_received([scan], Decimal("20000000"), column=1, vietcap=Decimal("5000000")) is None


def test_lines_adding_up_to_vndirect_are_taken_when_only_the_printed_total_is_misread_owner_25_12_2026():
    misread = NOTE.replace("214.162.431.431", "217.162.431.431")
    assert fin_income_received([misread], TOTAL_2025, column=1, vietcap=None) == {"received": "100505072927", "trang": 1, "cach": "cong"}
    # the lines and Vietcap agree but neither the lines nor the total is VNDirect's: still left out (the owner did not choose this)
    assert fin_income_received([misread], TOTAL_2025 + 1, column=1, vietcap=Decimal("100505072927")) is None


def test_a_gain_on_selling_preference_shares_is_not_a_dividend_owner_25_12_2026():
    scan = ("DOANH THU HOẠT ĐỘNG TÀI CHÍNH\n"
            "Lãi tiền gửi, tiền cho vay 28.658.572.893 1.000.000\n"
            "Lãi bán cô phiếu ưu đãi cổ tức 11.561.248.000 2.000.000\n"
            "Cộng 40.219.820.893 3.000.000\n")
    assert fin_income_received([scan], Decimal("40219820893"), column=1, vietcap=None)["received"] == "28658572893"


# --- 25/12/2026: năm tài chính không kết thúc 31/12 ---
FY_NOTE = ("DOANH THU HOẠT ĐỘNG TÀI CHÍNH\n"
           "Lãi tiền gửi 300.000.000 150.000.000\n"
           "Lãi chênh lệch tỷ giá 107.000.000 106.000.000\n"
           "Cộng 407.000.000 256.000.000\n")
JUNE = "cho năm tài chính kết thúc ngày 30 tháng 6 năm {y}\n"


def _quarters(first, *years):
    out = {}
    for i, total in enumerate(years):  # the year to 30/06/first+i in four quarters
        y = first + i
        for p, v in zip((f"{y - 1}-Q3", f"{y - 1}-Q4", f"{y}-Q1", f"{y}-Q2"), (total // 4,) * 3 + (total - 3 * (total // 4),)):
            out[p] = {"fin_income": str(v)}
    return out


def test_a_june_year_is_checked_against_its_own_four_quarters_owner_25_12_2026(tmp_path):
    from investment_agent.market.fin_income_notes import fiscal_received
    _write(_path(tmp_path, "AAA", "2026"), {"ma": "AAA", "nam": "2026", "trang": [JUNE.format(y=2026), FY_NOTE]})
    quarters = _quarters(2024, 200_000_000, 256_000_000, 407_000_000)
    got, missing = fiscal_received(tmp_path, "AAA", quarters, None, {})
    assert got == {"2025": {"received": "150000000", "nam": "2026", "trang": 2, "cach": "cong"},
                   "2026": {"received": "300000000", "nam": "2026", "trang": 2, "cach": "cong"}}
    assert missing == ["2024"]
    ok = {p: {"fin_interest": "1", "fin_dividends": "0", "fin_bond_interest": "0"} for p in ("2023-Q3", "2023-Q4", "2024-Q1", "2024-Q2")}
    assert fiscal_received(tmp_path, "AAA", quarters, None, ok)[1] == []  # its quarters' notes already agree
    quarters["2026-Q2"]["fin_income"] = "1"
    assert "2026" not in fiscal_received(tmp_path, "AAA", quarters, None, {})[0]


def test_a_year_filed_under_the_year_before_is_found_and_asked_for_under_that_name_owner_25_12_2026(tmp_path):
    """SBT's and CMG's year to 2025, 2026 is CafeF's 2024, 2025; CTD's year to 30/06/2026 is CafeF's 2026."""
    import json
    from investment_agent.market.fin_income_notes import fiscal_received, wanted_years
    _write(_path(tmp_path, "BBB", "2025"), {"ma": "BBB", "nam": "2025", "trang": [JUNE.format(y=2026) * 3, FY_NOTE]})
    got, missing = fiscal_received(tmp_path, "BBB", _quarters(2023, 1000, 2000, 256_000_000, 407_000_000), None, {})
    assert sorted(got) == ["2025", "2026"] and missing == ["2023", "2024"]
    _write(_path(tmp_path, "CCC", "2026"), {"ma": "CCC", "nam": "2026", "trang": [JUNE.format(y=2026) * 3 + JUNE.format(y=2025) * 4]})
    (tmp_path / "fundamentals").mkdir()
    for ma in ("BBB", "CCC"):
        (tmp_path / "fundamentals" / f"{ma}.json").write_text(json.dumps({"notes_fiscal_off": ["2023", "2024"], "notes_years_off": {"2021": {"fin": {}}}}),
                                                              encoding="utf-8")
    assert wanted_years(tmp_path, ["BBB", "CCC"]) == {"BBB": ["2023", "2022"], "CCC": ["2024", "2023"]}


def test_a_december_company_has_no_fiscal_years_apart_owner_25_12_2026(tmp_path):
    from investment_agent.market.fin_income_notes import fiscal_received
    _write(_path(tmp_path, "AAA", "2025"), {"ma": "AAA", "nam": "2025", "trang": ["cho năm tài chính kết thúc ngày 31/12/2025", FY_NOTE]})
    assert fiscal_received(tmp_path, "AAA", _quarters(2025, 407_000_000), None, {}) == ({}, [])


def test_a_deposit_line_whose_accents_the_scan_misread_is_still_interest_owner_25_12_2026():
    """DGW 2022: "Lãi tiên gửi ngân hàng" was left out of the interest without a word; its 2023 statement gives 45.586.914.864."""
    from decimal import Decimal

    from investment_agent.market.fin_income_notes import _received, fin_income_received
    page = "\n".join(["21.2 Doanh thu hoạt động tài chính", "VND", "Năm nay Năm trước", "Chiết khẩu thanh toán 82.623.905.230 78.600.195.237",
                      "| Lãi chênh lệch tỷ giá 79.289.335.109 64.038.403.300", "Lãi trái phiều 40.465.099.168 35.362.561.893",
                      "Lãi tiên gửi ngân hàng 5.121.815.696 908.208.829", "Khác 1.546.462.769 1.220.773.350",
                      "TÔNG CỘNG 209.046.617.972 180.130.142.609"])
    got = [fin_income_received([page], Decimal(v), column=c, vietcap=None) for c, v in ((1, "209046617972"), (2, "180130142609"))]
    assert [g["received"] for g in got] == ["45586914864", "36270770722"] and {g["cach"] for g in got} == {"cong"}
    assert all(map(_received, ("Lãi tiên gửi", "Lải tiến gừi", "Lãitiển gửi tiềncho vay", "Lai cho vay", "Cố tức", "Lợi nhuận được chia")))
    assert not any(map(_received, ("Lãi chênh lệch tỷ giá", "Lãi từ chuyền nhượng chứng khoán kinh doanh, đầu tư trái phiều", "Tiên lãi thanh toán chậm",
                                   "Lãi bản cổ phiếu ưu đãi cổ tức", "Lãi chuyển nhượng trái phiếu và chứng chỉ tiền gửi")))


def test_a_table_with_a_line_the_reader_cannot_name_is_not_added_up_owner_25_12_2026():
    """The lines add up to VNDirect whatever each one is, so a deposit line too garbled to know would be left out unsaid: not taken then,
    unless Vietcap's figure confirms the lines taken."""
    from investment_agent.market.fin_income_notes import fin_income_received
    page = lambda line: "\n".join(["5.2 Doanh thu hoạt động tài chính", "Năm nay Năm trước", "Lãi cho vay 60.000.000.000 1.000.000.000",  # noqa: E731
                                   f"{line} 30.000.000.000 2.000.000.000", "Khác 10.000.000.000 3.000.000.000", "Tổng cộng 100.000.000.000 6.000.000.000"])
    read = lambda line, vietcap=None: fin_income_received([page(line)], Decimal(100_000_000_000), column=1, vietcap=vietcap)  # noqa: E731
    assert read("Lui nịn gsi ngđn hang") is None
    assert read("Lui nịn gsi ngđn hang", Decimal(60_000_000_000))["cach"] == "vietcap"
    for named in ("Lãi chênh lệch tỷ giá", "Lãi bán các khoản đầu tư", "Chiết khẩu thanh toán", "Lãi được chia từ HOHTKD", "Lãi chậm thanh toán",
                  "Lãi do đánh giá lại các khoản có gốc ngoại tệ", "Lãi từ thoái vốn công ty con"):
        assert read(named)["received"] == "60000000000", named
    assert fin_income_received([page("Lui nịn gsi ngđn hang").replace("30.000.000.000", "-").replace("100.000", "70.000")], Decimal(70_000_000_000),
                               column=1, vietcap=None)["received"] == "60000000000"  # an unnamed line of nothing leaves nothing out
