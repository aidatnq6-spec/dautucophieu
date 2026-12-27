"""Ý kiến kiểm toán (owner, 13/12/2026; docs/superpowers/specs/2026-12-13-y-kien-kiem-toan-design.md)."""

import json
from datetime import datetime, timezone
from decimal import Decimal

from investment_agent.market.audit_opinions import (AuditStore, annual_reports, audit_section, audit_view, audited_profit, classify,
                                                    income_pages, stored_audit_view, sync_audit_opinions)

LETTER = ("Giải trình: Ban Tổng Giám đốc đã điều chỉnh dự phòng nhằm giúp cho BCTC năm 2020 không tiếp tục bị ý kiến kiểm toán ngoại trừ. "
          "Trách nhiệm của Ban Giám đốc.")
TOC = "MỤC LỤC Báo cáo của Ban Giám đốc 1 Báo cáo kiểm toán độc lập 3 - 4 Bảng cân đối kế toán 5"
REPORT = ("BÁO CÁO KIỂM TOÁN ĐỘC LẬP Kính gửi: Quý Cổ đông. Trách nhiệm của Ban Giám đốc ... Trách nhiệm của Kiểm toán viên Trách nhiệm "
          "của chúng tôi là đưa ra ý kiến về báo cáo tài chính hợp nhất.")
QUALIFIED = ("Cơ sở của ý kiến kiểm toán ngoại trừ Như trình bày tại Thuyết minh 34.3, chúng tôi đã không thể thu thập đầy đủ bằng chứng. "
             "Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi, ngoại trừ ảnh hưởng có thể có của vấn đề nêu tại đoạn trên, báo cáo "
             "tài chính hợp nhất đã phản ánh trung thực và hợp lý. Vấn đề cằn nhấn mạnh Chúng tôi xin lưu ý đến Thuyết minh 2.1.")
CLEAN = ("Ý kiến của Kiểm toán viên Theo ý kiến của chúng tôi, báo cáo tài chính hợp nhất đã phản ánh trung thực và hợp lý, trên các khía "
         "cạnh trọng yếu, tình hình tài chính hợp nhất của Tập đoàn.")
GOING = (CLEAN + " Các vấn đề cần nhắn mạnh Các điều kiện này cho thấy có sự tồn tại của yếu tố không chắc chắn trọng yếu có thể dẫn đến "
         "nghi ngờ đáng kể về khả năng hoạt động liên tục của Tập đoàn. Ý kiến kiểm toán của chúng tôi không liên quan đến vấn đề này.")
NUANCE = (CLEAN + " Vấn đề cần nhấn mạnh Mặc dù không đưa ra ý kiến ngoại trừ, chúng tôi lưu ý người đọc đến Thuyết minh số 39.")


def test_the_auditors_report_is_found_by_the_auditors_responsibilities_not_by_the_letter_or_contents():
    pages = [LETTER, TOC, "Báo cáo của Ban Giám đốc", REPORT, QUALIFIED, "Bảng cân đối kế toán", "Thuyết minh"]
    assert audit_section(pages) == {"pages": [4, 5, 6, 7], "text": pages[3:7]}
    assert audit_section([LETTER, TOC, "Bảng cân đối"]) is None
    assert audit_section([REPORT + " " + CLEAN])["pages"] == [1]


def test_kinds_of_opinion():
    q = classify([REPORT, QUALIFIED])
    assert q["kind"] == "ngoai_tru" and q["emphasis"] is True and q["going_concern"] is False
    assert q["quote"].startswith("Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi, ngoại trừ") and len(q["quote"]) <= 401
    c = classify([REPORT, CLEAN])
    assert c["kind"] == "chap_nhan" and c["emphasis"] is False and c["quote"].startswith("Ý kiến của Kiểm toán viên")
    g = classify([REPORT, GOING])
    assert g["kind"] == "chap_nhan" and g["emphasis"] is True and g["going_concern"] is True
    assert classify([REPORT, "Cơ sở của ý kiến trái ngược ... Ý kiến trái ngược Theo ý kiến của chúng tôi, do ảnh hưởng"])["kind"] == "trai_nguoc"
    assert classify([REPORT, "Cơ sở của việc từ chối đưa ra ý kiến ... Từ chối đưa ra ý kiến Chúng tôi không đưa ra ý kiến về báo cáo"]
                    )["kind"] == "tu_choi"


def test_a_negated_qualification_is_not_a_qualified_opinion():
    n = classify([REPORT, NUANCE])
    assert n["kind"] == "chap_nhan" and n["emphasis"] is True


def test_an_unrecognised_report_says_so():
    assert classify([REPORT, "trang mờ không đọc được"]) == {"kind": None, "emphasis": False, "going_concern": False, "quote": None}


def cafef_row(year, name, link, time=None):
    return {"Year": year, "Time": time or f"CN/{year}", "Name": name, "Link": link}


def test_annual_audited_reports_of_the_three_latest_years_consolidated_first():
    rows = [cafef_row(2026, "Báo cáo tài chính hợp nhất quý 3 năm 2026", "https://x/q3.pdf", "Q3/2026"),
            cafef_row(2025, "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "https://x/25hn.pdf?v=1"),
            cafef_row(2025, "Báo cáo tài chính công ty mẹ năm 2025 (đã kiểm toán)", "https://x/25me.pdf"),
            cafef_row(2024, "Báo cáo tài chính công ty mẹ năm 2024 (đã kiểm toán)", "https://x/24me.pdf"),
            cafef_row(2023, "Báo cáo tài chính hợp nhất năm 2023 (đã kiểm toán)", "https://x/23hn.pdf"),
            cafef_row(2022, "Báo cáo tài chính hợp nhất năm 2022 (đã kiểm toán)", "https://x/22hn.pdf"),
            cafef_row(2021, "Báo cáo tài chính hợp nhất năm 2021", "https://x/21.doc")]
    assert annual_reports(rows) == [{"nam": "2025", "url": "https://x/25hn.pdf", "nhan": "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)"},
                                    {"nam": "2024", "url": "https://x/24me.pdf", "nhan": "Báo cáo tài chính công ty mẹ năm 2024 (đã kiểm toán)"},
                                    {"nam": "2023", "url": "https://x/23hn.pdf", "nhan": "Báo cáo tài chính hợp nhất năm 2023 (đã kiểm toán)"}]


NOW = datetime(2026, 12, 13, 13, tzinfo=timezone.utc)


def web(rows, robots="User-agent: *\nAllow: /\n"):
    def get_text(url):
        if url.endswith("/robots.txt"):
            return robots
        if "FileBCTC.ashx" in url:
            return json.dumps({"Data": rows})
        raise OSError(url)
    return get_text


def test_sync_keeps_the_auditors_pages_by_year_and_does_not_read_a_year_twice(tmp_path):
    rows = [cafef_row(2025, "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "https://x.vn/25.pdf"),
            cafef_row(2024, "Báo cáo tài chính hợp nhất năm 2024 (đã kiểm toán)", "https://x.vn/24.pdf")]
    files = {"https://x.vn/25.pdf": [LETTER, REPORT, QUALIFIED], "https://x.vn/24.pdf": ["Bảng cân đối"]}
    got = []

    def get_bytes(url):
        got.append(url)
        return url.encode()
    out = sync_audit_opinions(tmp_path, ["AAA", "bad!"], get_text=web(rows), get_bytes=get_bytes, read_pdf=lambda d: files[d.decode()],
                              now=NOW, sleep=lambda s: None)
    assert out == {"read": 2, "errors": {}, "skipped": {}, "pending": 0}
    record = AuditStore(tmp_path / "audit-opinions").read("AAA")
    y25 = record["years"]["2025"]
    assert y25["trang"] == [2, 3] and y25["van_ban"] == [REPORT, QUALIFIED] and y25["nguon"] == "https://x.vn/25.pdf"
    assert y25["tieu_de"] == "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)" and y25["so_trang_doc"] == 3
    assert record["years"]["2024"]["trang"] == [] and record["years"]["2024"]["van_ban"] == []
    again = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=get_bytes, read_pdf=lambda d: files[d.decode()],
                                now=NOW, sleep=lambda s: None)
    assert again["read"] == 0 and len(got) == 2


def test_sync_respects_robots_and_retries_a_failing_file_three_times(tmp_path):
    rows = [cafef_row(2025, "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "https://x.vn/25.pdf")]
    out = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows, "User-agent: *\nDisallow: /\n"), get_bytes=lambda u: b"",
                              read_pdf=lambda d: [], now=NOW, sleep=lambda s: None)
    assert out["read"] == 0 and "AAA cafef" in out["skipped"]

    def boom(url):
        raise OSError("down")
    for _ in range(4):
        out = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=boom, read_pdf=lambda d: [], now=NOW, sleep=lambda s: None)
    assert out == {"read": 0, "errors": {}, "skipped": {}, "pending": 0}  # the fourth night leaves it


def test_sync_stops_at_the_file_limit_and_leaves_the_rest_pending(tmp_path):
    rows = [cafef_row(y, f"Báo cáo tài chính hợp nhất năm {y} (đã kiểm toán)", f"https://x.vn/{y}.pdf") for y in (2025, 2024, 2023)]
    out = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=lambda u: b"", read_pdf=lambda d: [REPORT, CLEAN],
                              now=NOW, sleep=lambda s: None, max_files=2)
    assert out["read"] == 2 and out["pending"] == 1


def test_view_newest_first_with_the_qualified_streak(tmp_path):
    store = AuditStore(tmp_path / "audit-opinions")
    year = lambda y, pages: {"tieu_de": f"BCTC hợp nhất năm {y}", "nguon": f"https://x.vn/{y}.pdf", "trang": [5, 6] if pages else [],  # noqa: E731
                             "van_ban": pages, "so_trang_doc": 20, "lay_luc": NOW.isoformat()}
    store.save("AAA", {"ma": "AAA", "years": {"2023": year(2023, [REPORT, CLEAN]), "2024": year(2024, [REPORT, QUALIFIED]),
                                                "2025": year(2025, [REPORT, QUALIFIED])}})
    view = stored_audit_view(tmp_path, "AAA")
    assert [y["nam"] for y in view["years"]] == ["2025", "2024", "2023"]
    assert [y["kind"] for y in view["years"]] == ["ngoai_tru", "ngoai_tru", "chap_nhan"] and view["qualified_streak"] == 2
    assert view["years"][0]["pages"] == [5, 6] and view["years"][0]["tieu_de"] == "BCTC hợp nhất năm 2025"
    assert audit_view({"years": {"2025": year(2025, [])}})["years"][0]["missing"] == "Không thấy báo cáo kiểm toán trong 20 trang đầu"
    assert stored_audit_view(tmp_path, "BBB") == {"years": [], "qualified_streak": 0, "ban_nien": [], "fiscal_year_end": None}


def test_ocr_slips_in_the_opinion_heading_are_still_read():
    """Live run 13/12/2026: "Ý hiển của Kiểm toán viên The ÿ kiến", "y kin cua kim toan vien"."""
    slip = "Ý hiển của Kiểm toán viên The ÿ kiến của chúng tôi, báo cáo tài chính hợp nhất đã phản ánh trung thực và hợp lý"
    assert classify([REPORT, slip])["kind"] == "chap_nhan"
    assert audit_section(["Mục lục", "y kin cua kim toan vien theo ' kien coa chung tol, bao cao"])["pages"] == [2]
    assert classify(["y kin cua kim toan vien theo ' kien coa chung tol, bao cao"])["kind"] == "chap_nhan"


def test_a_long_independent_auditors_report_page_is_found_when_the_responsibilities_are_garbled_but_not_the_contents_page():
    garbled = "BÁO CÁO KIỂM TOÁN ĐỘC LẬP " + "chữ méo " * 200
    assert audit_section([TOC, "Bảng cân đối", garbled, "Ý kiến ..."])["pages"] == [3, 4, 5, 6][:2]
    assert audit_section([TOC, "Bảng cân đối"]) is None


def test_the_quote_is_the_opinion_paragraph_not_an_earlier_mention():
    text = ("Trách nhiệm của Kiểm toán viên ... cơ sở cho ý kiến kiểm toán ngoại trừ của chúng tôi. Cơ sở của ý kiến kiểm toán ngoại trừ "
            "Như trình bày tại Thuyết minh 6(a). Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi, ngoại trừ ảnh hưởng")
    q = classify([text])
    assert q["kind"] == "ngoai_tru" and q["quote"].startswith("Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi")


def test_a_short_source_file_is_said_to_be_short():
    view = audit_view({"years": {"2023": {"tieu_de": "BCTC 2023", "nguon": "u", "trang": [], "van_ban": [], "so_trang_doc": 7}}})
    assert view["years"][0]["missing"] == "Tệp nguồn chỉ có 7 trang, không có báo cáo kiểm toán"


# Lợi nhuận đối chiếu BCTC đã kiểm toán (owner, 13/12/2026): the profit after tax line of the audited annual income statement, read
# from the same first pages as the auditor's report; the page shapes below are those of real statements read 13/12/2026 (OCR)

CORPORATE = ("BÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH HỢP NHẤT\nĐơn vị: VND\n"
             "13. Tổng lợi nhuận kế toán trước thuế 50 6.004.702.036.280 735.998.810.618\n"
             "16. Lợi nhuận sau thuế thu nhập 60 5.216.952.296.337 591.091.587.455\ndoanh nghiệp (60=50-51-52)\n"
             "16.1. Lợi nhuận sau thuế của cổ đông của 61 5.213.612.063.223 631.130.749.304\n"
             "16.2. Lợi nhuận/(lỗ) sau thuế của cổ đông 62 3.340.233.114 (40.039.161.849)")
SPLIT = ("BẢO CAO KÉT QUÁ HOẠT ĐỘNG KINH DOANH HỢP NHAT —\nĐơn vị tính: VND\n18. Lợi nhuận thuần sau thuế TNDN\n"
         "(60 = 50 - 51 - 52) 60 1.228.735.173.562 | 990.761.729.138\n"
         "18.1 Lợi nhuận sau thuê của công ty mẹ 61 1228.735.173.562 | 990.761.729.138")
CODE_FIRST = ("BÁO CÁO KÉT QUẢ HOẠT ĐỘNG KINH DOANH TỎNG HỢP\nĐơn vị tính: đồng\n"
              "50 Tổng lợi nhuận kế toán trước thuế 302.258.272.143 272.733.661.733\n60 Lợi nhuận sau thuế TNDN 257.194.601.364 237.674.042.229")
BANK = ("BẢO CÁO KẾT QUÁ HOẠT ĐỘNG HỢP NHẤT\nĐơn vị: Triệu VND\nXI. Lợi nhuận sau thuế 30.430.130 7.118\n"
        "Lợi nhuận thuần của Ngân hàng mẹ 29.904.264 25.212.049")
BANK_NO_UNIT = "BÁO CÁO KÉT QUÁ HOẠT ĐỘNG HỢP NHÁT\nXI Tổng lợi nhuận trước thuê 19.538.776 21.005.871\nXII Lợi nhuận sau thuế 15.624.699 16.789.768"
LOSS = ("BÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH\nĐơn vị tính: VND\n"
        "15. Lợi nhuận/(lỗ) sau thuế thu nhập doanh nghiệp 60 (12.345.678.901) 4.567.890.123")
BALANCE = "BẢNG CÂN ĐỐI KẾ TOÁN\nĐơn vị: VND\n11. Lợi nhuận sau thuế chưa phân phối 421 855.015.369.429 679.256.237.885"


def test_the_profit_after_tax_line_and_its_unit():
    assert audited_profit([CORPORATE]) == {"value": Decimal("5216952296337"), "unit": 1, "line": "16. Lợi nhuận sau thuế thu nhập 60 "
                                           "5.216.952.296.337 591.091.587.455", "page": 0}
    assert audited_profit([SPLIT])["value"] == Decimal("1228735173562") and audited_profit([SPLIT])["unit"] == 1
    assert audited_profit([CODE_FIRST])["value"] == Decimal("257194601364") and audited_profit([CODE_FIRST])["unit"] == 1
    bank = audited_profit([BANK])
    assert bank["value"] == Decimal("30430130") and bank["unit"] == 1_000_000
    assert audited_profit([BANK_NO_UNIT])["value"] == Decimal("15624699") and audited_profit([BANK_NO_UNIT])["unit"] is None
    assert audited_profit([LOSS])["value"] == Decimal("-12345678901")


def test_no_line_found_is_said_and_retained_earnings_are_not_the_profit():
    assert audited_profit([BALANCE]) == {"value": None, "unit": None, "line": None, "page": None}
    assert audited_profit([]) == {"value": None, "unit": None, "line": None, "page": None}


def test_income_pages_are_the_titled_pages_with_a_profit_after_tax_line():
    pages = [REPORT, CLEAN, BALANCE, CORPORATE, "Thuyết minh: lợi nhuận sau thuế được phân phối", CORPORATE]
    assert income_pages(pages) == {"pages": [4, 6], "text": [CORPORATE, CORPORATE]}
    assert income_pages([REPORT, BALANCE]) == {"pages": [], "text": []}


def test_sync_keeps_the_income_statement_pages_and_reads_an_old_year_again_once(tmp_path):
    rows = [cafef_row(2025, "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "https://x.vn/25.pdf")]
    store = AuditStore(tmp_path / "audit-opinions")
    store.save("AAA", {"ma": "AAA", "years": {"2025": {"tieu_de": "x", "nguon": "https://x.vn/25.pdf", "trang": [1, 2], "van_ban": [REPORT, CLEAN],
                                                       "so_trang_doc": 20, "lay_luc": NOW.isoformat()}}})
    got = []

    def get_bytes(url):
        got.append(url)
        return url.encode()
    read = lambda d: [REPORT, CLEAN, BALANCE, CORPORATE]  # noqa: E731
    out = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=get_bytes, read_pdf=read, now=NOW, sleep=lambda s: None)
    assert out["read"] == 1
    y = store.read("AAA")["years"]["2025"]
    assert y["kqkd"] == {"trang": [4], "van_ban": [CORPORATE]} and y["van_ban"] == [REPORT, CLEAN, BALANCE, CORPORATE]
    again = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=get_bytes, read_pdf=read, now=NOW, sleep=lambda s: None)
    assert again["read"] == 0 and len(got) == 1
    none = sync_audit_opinions(tmp_path / "b", ["AAA"], get_text=web(rows), get_bytes=get_bytes, read_pdf=lambda d: [REPORT, CLEAN],
                               now=NOW, sleep=lambda s: None)
    assert none["read"] == 1 and AuditStore(tmp_path / "b" / "audit-opinions").read("AAA")["years"]["2025"]["kqkd"] == {"trang": [], "van_ban": []}
    json.dumps(store.read("AAA"))


def test_the_view_gives_each_year_its_audited_profit_or_why_not():
    year = lambda kq: {"tieu_de": "x", "nguon": "u", "trang": [1], "van_ban": [REPORT, CLEAN], "so_trang_doc": 20, **kq}  # noqa: E731
    view = audit_view({"years": {"2025": year({"kqkd": {"trang": [11], "van_ban": [CORPORATE]}}), "2024": year({"kqkd": {"trang": [], "van_ban": []}}),
                                 "2023": year({"kqkd": {"trang": [9], "van_ban": [BALANCE]}}), "2022": year({})}})
    p = [y["loi_nhuan"] for y in view["years"]]
    assert p[0] == {"value": Decimal("5216952296337"), "unit": 1, "page": 11, "line": "16. Lợi nhuận sau thuế thu nhập 60 5.216.952.296.337 "
                    "591.091.587.455", "missing": None}
    assert p[1]["value"] is None and p[1]["missing"] == "Không thấy trang báo cáo kết quả kinh doanh trong 20 trang đầu"
    assert p[2]["value"] is None and p[2]["missing"] == "Không nhận ra dòng lợi nhuận sau thuế (trang 9, chữ đọc bằng OCR có thể mờ)"
    assert p[3] is None  # read before the income statement was kept: read again by the next 20:00 run


def test_each_audited_year_says_where_its_comparative_figures_are_restated_owner_21_12_2026():
    """Số liệu so sánh được trình bày lại (owner, 21/12/2026; Đọc BCTC IV.1, HAG 2019): the first line of the kept pages, auditor's report
    then income statement, whose column says "(trình bày lại)" or that speaks of điều chỉnh hồi tố, with its page; the column title above a
    bare "(trình bày lại)" is shown with it."""
    from investment_agent.market.audit_opinions import restated
    clean = {"van_ban": ["Ý kiến của kiểm toán viên\nTheo ý kiến của chúng tôi"], "trang": [9],
             "kqkd": {"trang": [12], "van_ban": ["BÁO CÁO KẾT QUẢ\nChỉ tiêu Năm nay Năm trước\nLợi nhuận sau thuế 5 4"]}}
    assert restated(clean) == {"found": False, "page": None, "line": None}
    column = {**clean, "kqkd": {"trang": [12, 13], "van_ban": ["BÁO CÁO", "Chỉ tiêu Năm nay Năm trước\n  (Trình bày lại)  \nDoanh thu 5 4"]}}
    assert restated(column) == {"found": True, "page": 13, "line": "Chỉ tiêu Năm nay Năm trước (Trình bày lại)"}
    note = {**clean, "van_ban": ["Ý kiến", "Như trình bày tại thuyết minh số 39, công ty đã điều chỉnh hồi tố số liệu năm 2018"], "trang": [9, 10]}
    assert restated(note) == {"found": True, "page": 10,
                              "line": "Như trình bày tại thuyết minh số 39, công ty đã điều chỉnh hồi tố số liệu năm 2018"}
    assert restated({"van_ban": [], "trang": []}) is None  # nothing kept to read
    assert restated({"van_ban": ["chúng tôi đã trình bày lại quan điểm"], "trang": [9]})["found"] is False  # not a column, not hồi tố
    view = audit_view({"years": {"2025": column}})
    assert view["years"][0]["restated"]["page"] == 13


# Thuyết minh Số liệu so sánh (owner, 21/12/2026): the whole latest annual file of a ticker whose comparative column says "(trình bày lại)"
BALANCE = "BẢNG CÂN ĐỐI KẾ TOÁN\nChỉ tiêu Số cuối năm Số đầu năm (trình bày lại)\nTổng tài sản 10 9"
INCOME = "BÁO CÁO KẾT QUẢ\nChỉ tiêu Năm nay Năm trước (trình bày lại)\nLãi cơ bản trên cổ phiếu 3.325 2.589"
EPS_NOTE = "29. Lãi cơ bản trên cổ phiếu\nNăm 2024 (trình bày lại) Năm 2024 (theo báo cáo trước đây)"
POLICY = "Trong giai đoạn xác định giá trị, ngân hàng phải điều chỉnh hồi tố những giá trị tạm thời; áp dụng phi hồi tố nghị định"
NOTE_52 = ("52. SỐ LIỆU SO SÁNH\nSố liệu so sánh là số liệu của báo cáo năm 2024 và đã được trình bày lại theo văn bản số 238/KTNN\n"
           "Khoản mục Số đã trình bày Điều chỉnh Số trình bày lại\nCho vay khách hàng 2.018.043.649 68.200 2.018.111.939")
NOTE_52_NEXT = "Khoản mục Số đã trình bày Điều chỉnh Số trình bày lại\nThu nhập lãi 138.288.411 (4.598) 138.283.813"
BASIS = "Số liệu so sánh của báo cáo tài chính hợp nhất và các thuyết minh tương ứng là số liệu của báo cáo năm 2024"


def test_the_whole_file_keeps_the_restated_pages_and_the_comparatives_note_verbatim():
    from investment_agent.market.audit_opinions import comparative_pages
    pages = ["Bìa", BASIS, BALANCE, "Thuyết minh khác", POLICY, NOTE_52, NOTE_52_NEXT, "Chữ ký"]
    kept = comparative_pages(pages)
    assert kept == {"trang": [3, 6, 7], "van_ban": [BALANCE, NOTE_52, NOTE_52_NEXT]}  # the basis paragraph and policy text are not kept
    assert comparative_pages(["Bìa", "Không có gì"]) == {"trang": [], "van_ban": []}


def test_a_file_restating_only_earnings_per_share_is_told_apart_from_one_restating_its_figures():
    """Five whole files OCR'd on 21/12/2026: two restated balance sheet and notes, three only the earnings per share (VAS 30, after bonus
    shares or a reward fund): a page naming the earnings per share counts as that, the income statement's column title included."""
    from investment_agent.market.audit_opinions import restated_full
    eps = restated_full({"trang": [13, 77], "van_ban": [INCOME, EPS_NOTE], "so_trang": 103})
    assert eps == {"beyond_eps": False, "pages": [], "eps_pages": [13, 77], "lines": [], "note": None, "so_trang": 103, "dieu_chinh": None}
    full = restated_full({"trang": [3, 13, 71, 72], "van_ban": [BALANCE, INCOME, NOTE_52, NOTE_52_NEXT], "so_trang": 138})
    assert full["beyond_eps"] is True and full["pages"] == [3, 71, 72] and full["eps_pages"] == [13]
    assert full["lines"] == [{"page": 3, "line": "Chỉ tiêu Số cuối năm Số đầu năm (trình bày lại)"},
                             {"page": 71, "line": "Số liệu so sánh là số liệu của báo cáo năm 2024 và đã được trình bày lại theo văn bản số 238/KTNN"}]
    assert full["note"]["pages"] == [71, 72] and full["note"]["text"].startswith("52. SỐ LIỆU SO SÁNH Số liệu so sánh là số liệu")
    assert restated_full(None) is None


def test_the_whole_file_is_read_for_the_latest_restated_year_only_four_a_night(tmp_path):
    from investment_agent.market.audit_opinions import sync_comparative_notes
    store = AuditStore(tmp_path / "audit-opinions")
    restated_year = {"nguon": "https://x.vn/{}.pdf", "trang": [9], "van_ban": ["Ý kiến"], "kqkd": {"trang": [12], "van_ban": [INCOME]}}
    clean_year = {"nguon": "https://x.vn/c.pdf", "trang": [9], "van_ban": ["Ý kiến"], "kqkd": {"trang": [12], "van_ban": ["BÁO CÁO"]}}
    for i, ma in enumerate(("AAA", "BBB", "CCC", "DDD", "EEE")):
        store.save(ma, {"ma": ma, "years": {"2025": {**restated_year, "nguon": f"https://x.vn/{ma}.pdf"},
                                            "2024": {**restated_year, "nguon": f"https://x.vn/{ma}24.pdf"}}})
    store.save("FFF", {"ma": "FFF", "years": {"2025": clean_year}})
    got = []

    def get_bytes(url):
        got.append(url)
        return url.encode()
    out = sync_comparative_notes(tmp_path, ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"], get_text=web([]), get_bytes=get_bytes,
                                 read_all=lambda d: ["Bìa", BALANCE, NOTE_52], now=NOW, sleep=lambda s: None)
    assert out == {"read": 4, "errors": {}, "skipped": {}, "pending": 1}
    assert got == [f"https://x.vn/{m}.pdf" for m in ("AAA", "BBB", "CCC", "DDD")]  # the latest year only, never a clean one
    kept = store.read("AAA")["years"]["2025"]["toan_van"]
    assert kept["trang"] == [2, 3] and kept["so_trang"] == 3 and kept["lay_luc"] == NOW.isoformat()
    assert "toan_van" not in store.read("AAA")["years"]["2024"]
    again = sync_comparative_notes(tmp_path, ["AAA", "EEE"], get_text=web([]), get_bytes=get_bytes, read_all=lambda d: ["Bìa"], now=NOW,
                                   sleep=lambda s: None)
    assert again["read"] == 1 and got[-1] == "https://x.vn/EEE.pdf"

    def boom(url):
        raise OSError("down")
    store.save("GGG", {"ma": "GGG", "years": {"2025": {**restated_year, "nguon": "https://x.vn/GGG.pdf"}}})
    for _ in range(4):
        out = sync_comparative_notes(tmp_path, ["GGG"], get_text=web([]), get_bytes=boom, read_all=lambda d: [], now=NOW, sleep=lambda s: None)
    assert out == {"read": 0, "errors": {}, "skipped": {}, "pending": 0, "da_bo": ["GGG trọn 2025"]}  # three nights, then left
    blocked = sync_comparative_notes(tmp_path, ["GGG"], get_text=web([], "User-agent: *\nDisallow: /\n"), get_bytes=boom,
                                     read_all=lambda d: [], now=NOW, sleep=lambda s: None)
    assert blocked["read"] == 0


# Bảng điều chỉnh (owner, 21/12/2026): the shape of a real restated bank's note, figures made up
TABLE_1 = ("52. SỐ LIỆU SO SÁNH\nSố liệu so sánh … đã được trình bày lại theo văn bản số 1/KTNN\nĐơn vị: Triệu VND\n"
           "ti Khoản me Sốđãtrìnhbảy Điềuchinh Số trình bày lại\nBÁO CÁO TÌNH HÌNH TÀI CHÍNH HỢP NHẤT\n"
           "| Dự phòng rủi ro cho vay khách hàng (38.000) 600 (37.400)\n"
           "| Vốn và các quỹ 144.000 73 144.073\n"
           "Lợi nhuận chưa phần phối 36.000 72 36.072\n"
           ":i TỐNG NỢ PHẢI TRẢ VÀ VỐN CHỦ SỞ HỮU 2.760.000 115 _ 2.760.115 z")
TABLE_2 = ("1 Khoản mục Sốdđãtrìnhbảy Đểềuchinh Số trình bày Lại\nBÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH HỢP NHẤT\n"
           "Chi phí hoạt động khác (10.855) (19) (10.674)\n"
           "Tổng Lợi nhuận trước thuế 31.984 91 32.075\n"
           "Lợi nhuận sau thuế 25.604 73 25.677\n"
           "ñ Lợi nhuận thuần của Ngân hàng mẹ 25.140 - 25.140\n"
           "lj 53. SỰ KIỆN PHÁT SINH SAU NGÀY KẾT THÚC NĂM TÀI CHÍNH")


def test_the_adjustment_table_gives_equity_and_profit_only_where_the_row_adds_up():
    """What was shown + the adjustment = what is shown now, exactly as printed, in the unit the page states; a row OCR misread is
    named, never corrected; rows other than equity, retained earnings and profit are left out."""
    from investment_agent.market.audit_opinions import adjustment_table
    t = adjustment_table([71, 72], [TABLE_1, TABLE_2])
    assert t["unit"] == 1_000_000
    assert t["rows"] == [
        {"key": "equity", "label": "Vốn và các quỹ", "old": "144000", "adj": "73", "new": "144073", "page": 71},
        {"key": "retained", "label": "Lợi nhuận chưa phần phối", "old": "36000", "adj": "72", "new": "36072", "page": 71},
        {"key": "pbt", "label": "Tổng Lợi nhuận trước thuế", "old": "31984", "adj": "91", "new": "32075", "page": 72},
        {"key": "npat", "label": "Lợi nhuận sau thuế", "old": "25604", "adj": "73", "new": "25677", "page": 72},
        {"key": "npat_parent", "label": "Lợi nhuận thuần của Ngân hàng mẹ", "old": "25140", "adj": "0", "new": "25140", "page": 72}]
    assert t["unread"] == []
    off = TABLE_2.replace("Lợi nhuận sau thuế 25.604 73 25.677", "Lợi nhuận sau thuế 25.604 73 25.877")
    t = adjustment_table([72], [off])
    assert [r["key"] for r in t["rows"]] == ["pbt", "npat_parent"] and t["unread"] == [{"label": "Lợi nhuận sau thuế", "page": 72}]
    assert t["unit"] is None  # the page with the unit was not given
    assert adjustment_table([9], ["Lợi nhuận sau thuế 25.604 73 25.677"]) is None  # no table header: not an adjustment table
    loss = ("Mã số Chỉ tiêu Số đã báo cáo Điều chỉnh Số trình bày lại\n421 Lợi nhuận sau thuế chưa phân phối (1.200) (300) (1.500)\n"
            "60 Lợi nhuận sau thuế thu nhập doanh nghiệp 500 (300) 200")
    t = adjustment_table([40], [loss])
    assert t["rows"] == [{"key": "retained", "label": "Lợi nhuận sau thuế chưa phân phối", "old": "-1200", "adj": "-300", "new": "-1500", "page": 40},
                         {"key": "npat", "label": "Lợi nhuận sau thuế thu nhập doanh nghiệp", "old": "500", "adj": "-300", "new": "200", "page": 40}]


def test_a_held_tickers_adjustment_table_is_told_once_on_telegram_owner_21_12_2026(tmp_path):
    """Báo bảng điều chỉnh (owner, 21/12/2026): the rows that add up, as printed, for the tickers held; marked told only once sent."""
    from investment_agent.market.audit_opinions import restatement_note_run
    store = AuditStore(tmp_path / "audit-opinions")
    table_year = {"nguon": "https://x.vn/a.pdf", "trang": [9], "van_ban": ["Ý kiến"], "kqkd": {"trang": [12], "van_ban": [INCOME]},
                  "toan_van": {"trang": [71, 72], "van_ban": [TABLE_1, TABLE_2], "so_trang": 138, "lay_luc": NOW.isoformat()}}
    eps_year = {**table_year, "toan_van": {"trang": [13], "van_ban": [INCOME], "so_trang": 90, "lay_luc": NOW.isoformat()}}
    store.save("AAA", {"ma": "AAA", "years": {"2025": table_year}})
    store.save("BBB", {"ma": "BBB", "years": {"2025": table_year}})  # not held
    store.save("CCC", {"ma": "CCC", "years": {"2025": eps_year}})  # earnings per share only: nothing to tell
    sent = []
    assert restatement_note_run(tmp_path, held={"AAA", "CCC"}, send=lambda t: False) == {"new": 1, "sent": False}
    assert restatement_note_run(tmp_path, held={"AAA", "CCC"}, send=lambda t: sent.append(t) or True) == {"new": 1, "sent": True}
    assert sent == ["BCTC trình bày lại có bảng điều chỉnh\n"
                    "AAA BCTC năm 2025 (triệu đồng): Vốn và các quỹ 144.000 → 144.073 (+73, trang 71); Lợi nhuận chưa phần phối 36.000 → "
                    "36.072 (+72, trang 71); Tổng Lợi nhuận trước thuế 31.984 → 32.075 (+91, trang 72); Lợi nhuận sau thuế 25.604 → 25.677 "
                    "(+73, trang 72); Lợi nhuận thuần của Ngân hàng mẹ 25.140 → 25.140 (0, trang 72)\n"
                    "Chỉ dòng cộng khớp, số in trong bảng; xem Chất lượng báo cáo (P/B tính lại, thuyết minh số liệu so sánh)."]
    assert restatement_note_run(tmp_path, held={"AAA"}, send=lambda t: sent.append(t) or True) == {"new": 0, "sent": False}


def test_a_newer_restated_half_year_is_read_whole_after_the_annual_files_owner_21_12_2026(tmp_path):
    """Đọc trọn BCTC bán niên (owner, 21/12/2026): the latest reviewed half-year, when newer than the latest annual statements and its
    kept pages say restated, shares the night's four files, the annual ones first."""
    from investment_agent.market.audit_opinions import sync_comparative_notes
    store = AuditStore(tmp_path / "audit-opinions")
    annual = {"nguon": "https://x.vn/{}.pdf", "trang": [9], "van_ban": ["Ý kiến"], "kqkd": {"trang": [12], "van_ban": [INCOME]}}
    half = {"trang": [3, 4], "van_ban": ["Kết luận của kiểm toán viên", BALANCE]}
    store.save("AAA", {"ma": "AAA", "years": {"2025": {**annual, "nguon": "https://x.vn/A25.pdf"}},
                       "ban_nien": {"2026": {**half, "nguon": "https://x.vn/A6T26.pdf"}}})
    store.save("BBB", {"ma": "BBB", "years": {"2025": {**annual, "nguon": "https://x.vn/B25.pdf", "toan_van": {"trang": [], "van_ban": []}}},
                       "ban_nien": {"2025": {**half, "nguon": "https://x.vn/B6T25.pdf"}}})  # not newer than the annual: never read
    store.save("CCC", {"ma": "CCC", "years": {"2025": {**annual, "nguon": "https://x.vn/C25.pdf"}}})
    got = []
    out = sync_comparative_notes(tmp_path, ["AAA", "BBB", "CCC"], get_text=web([]), get_bytes=lambda u: got.append(u) or u.encode(),
                                 read_all=lambda d: ["Bìa", BALANCE], now=NOW, sleep=lambda s: None, max_files=2)
    assert got == ["https://x.vn/A25.pdf", "https://x.vn/C25.pdf"] and out["pending"] == 1  # annual files first
    out = sync_comparative_notes(tmp_path, ["AAA", "BBB", "CCC"], get_text=web([]), get_bytes=lambda u: got.append(u) or u.encode(),
                                 read_all=lambda d: ["Bìa", BALANCE], now=NOW, sleep=lambda s: None)
    assert got[2:] == ["https://x.vn/A6T26.pdf"] and out["read"] == 1
    assert store.read("AAA")["ban_nien"]["2026"]["toan_van"]["trang"] == [2]
    view = audit_view(store.read("AAA"))
    assert view["ban_nien"][0]["restated_full"]["beyond_eps"] is True and view["ban_nien"][0]["restated"]["found"] is True


def test_a_held_tickers_newer_half_year_table_is_told_too(tmp_path):
    from investment_agent.market.audit_opinions import restatement_note_run
    store = AuditStore(tmp_path / "audit-opinions")
    table = {"trang": [40], "van_ban": [TABLE_1], "so_trang": 50, "lay_luc": NOW.isoformat()}
    store.save("AAA", {"ma": "AAA", "years": {"2025": {"trang": [], "van_ban": []}},
                       "ban_nien": {"2026": {"trang": [3], "van_ban": [BALANCE], "toan_van": table}}})
    sent = []
    assert restatement_note_run(tmp_path, held={"AAA"}, send=lambda t: sent.append(t) or True)["sent"] is True
    assert "AAA BCTC bán niên 6 tháng 2026 (triệu đồng): Vốn và các quỹ 144.000 → 144.073 (+73, trang 40)" in sent[0]


def test_the_fiscal_year_end_is_read_from_the_newest_stored_annual_pages_and_only_a_year_not_ending_in_december_gets_a_note():
    # Ghi chú năm tài chính (owner, 23/12/2026): VNDirect's years are calendar years; a company whose own year ends 30/06 is told so
    from investment_agent.market.audit_opinions import fiscal_note, fiscal_year_end
    record = {"years": {"2024": {"van_ban": ["Báo cáo tài chính hợp nhất cho năm tài chính kết thúc ngày 30 tháng 6 năm 2024"]},
                        "2025": {"van_ban": ["không có ngày"], "kqkd": {"trang": [5], "van_ban": ["cho năm kết thúc ngày 30/06/2025"]}},
                        "2023": {"van_ban": ["năm tài chính kết thúc ngày 31 tháng 12 năm 2023"]}}}
    assert fiscal_year_end(record) == {"ngay": 30, "thang": 6, "nam": "2025"}
    assert fiscal_year_end({"years": {"2025": {"van_ban": ["kỳ kết thúc ngày 30 tháng 6 năm 2025"]}}}) is None  # a half-year period is no year
    assert fiscal_year_end(None) is None
    assert fiscal_note({"ngay": 31, "thang": 12, "nam": "2025"}) is None and fiscal_note(None) is None
    assert fiscal_note({"ngay": 30, "thang": 6, "nam": "2025"}) == (
        "Năm ở đây là năm dương lịch của VNDirect (cộng 4 quý, đến 31/12); BCTC năm đã kiểm toán của mã kết thúc ngày 30/06 "
        "(đọc từ BCTC năm 2025), nên số năm không trùng số trên BCTC kiểm toán.")
    assert audit_view(record)["fiscal_year_end"] == {"ngay": 30, "thang": 6, "nam": "2025"}


def test_without_a_dated_audit_page_the_fiscal_year_end_is_read_from_the_whole_statement_kept_its_most_common_date_won(tmp_path):
    # Ghi chú năm tài chính (owner, 23/12/2026): the full text of data/bctc-text when the stored audit pages name no year end
    import gzip
    from investment_agent.market.audit_opinions import stored_audit_view, stored_fiscal_year_end
    write = lambda path, data: (path.parent.mkdir(parents=True, exist_ok=True), path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8"))  # noqa: E731
    write(tmp_path / "audit-opinions" / "AAA.json", {"ma": "AAA", "years": {"2025": {"van_ban": ["Ý kiến của kiểm toán viên"], "trang": [3]}}, "ban_nien": {}})
    assert stored_fiscal_year_end(tmp_path, "AAA") is None  # no full text kept either: nothing said
    folder = tmp_path / "bctc-text" / "AAA"
    folder.mkdir(parents=True)
    with gzip.open(folder / "2025.json.gz", "wt", encoding="utf-8") as f:
        json.dump({"ma": "AAA", "nam": "2025", "trang": ["cho năm tài chính kết thúc ngày 30 tháng 6 năm 2025", "kết thúc ngày 30/06/2025",
                                                         "năm kết thúc ngày 31 tháng 15 năm 2025",  # OCR: no such month
                                                         "năm tài chính kết thúc ngày 50 tháng 6", "cho năm tài chính kết thúc ngày 30 tháng 6"]}, f)
    assert stored_fiscal_year_end(tmp_path, "AAA") == {"ngay": 30, "thang": 6, "nam": "2025"}
    assert stored_audit_view(tmp_path, "AAA")["fiscal_year_end"] == {"ngay": 30, "thang": 6, "nam": "2025"}
    write(tmp_path / "audit-opinions" / "BBB.json", {"ma": "BBB", "years": {"2025": {"van_ban": ["năm tài chính kết thúc ngày 31 tháng 3 năm 2025"],
                                                                                        "trang": [3]}}, "ban_nien": {}})
    assert stored_fiscal_year_end(tmp_path, "BBB") == {"ngay": 31, "thang": 3, "nam": "2025"}  # the audit pages first
    assert stored_fiscal_year_end(tmp_path, "../x") is None


def test_each_annual_report_carries_the_end_of_its_own_year_the_latest_date_its_pages_name():
    rec = {"years": {"2024": {"van_ban": ["cho năm tài chính kết thúc ngày 30 tháng 6 năm 2025", "Báo cáo cho năm kết thúc ngày 30/6/2024 "
                                          "được kiểm toán bởi công ty khác"], "trang": [3, 4]},
                     "2023": {"van_ban": ["Ý kiến kiểm toán viên"], "trang": [3]}}, "ban_nien": {}}
    rows = {r["nam"]: r for r in audit_view(rec)["years"]}
    assert rows["2024"]["ket_thuc"] == {"ngay": 30, "thang": 6, "nam": 2025} and rows["2023"]["ket_thuc"] is None


def test_a_whole_file_read_over_several_nights_uses_up_no_try_and_a_file_left_is_named_owner_27_12_2026(tmp_path):
    from investment_agent.insights.whole_file import StillReading
    from investment_agent.market.audit_opinions import sync_comparative_notes
    store = AuditStore(tmp_path / "audit-opinions")
    store.save("AAA", {"ma": "AAA", "years": {"2025": {"nguon": "https://x.vn/A.pdf", "trang": [9], "van_ban": ["Ý kiến"],
                                                       "kqkd": {"trang": [12], "van_ban": [INCOME]}}}})

    def run(exc):
        def read_all(data):
            raise exc
        return sync_comparative_notes(tmp_path, ["AAA"], get_text=web([]), get_bytes=lambda u: b"x", read_all=read_all, now=NOW,
                                      sleep=lambda s: None)
    for _ in range(4):
        assert run(StillReading("đã đọc 20/100 trang dạng ảnh")) == {
            "read": 0, "errors": {}, "skipped": {}, "pending": 0, "dang_doc": {"AAA trọn 2025": "đã đọc 20/100 trang dạng ảnh"}}
    for _ in range(3):
        assert run(RuntimeError("hỏng"))["errors"] == {"AAA trọn 2025": "error:RuntimeError: hỏng"}
    assert run(RuntimeError("hỏng")) == {"read": 0, "errors": {}, "skipped": {}, "pending": 0, "da_bo": ["AAA trọn 2025"]}


def test_an_audit_report_out_of_time_goes_on_the_next_night_owner_27_12_2026(tmp_path):
    from investment_agent.insights.whole_file import StillReading
    rows = [{"Year": 2025, "Time": "CN/2025", "Name": "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "Link": "https://x.vn/25.pdf"}]

    def slow(data):
        raise StillReading("đã đọc 12/20 trang dạng ảnh")
    run = lambda read_pdf: sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=lambda u: b"x", read_pdf=read_pdf, now=NOW, sleep=lambda s: None)  # noqa: E731
    for _ in range(4):
        out = run(slow)
        assert out["dang_doc"] == {"AAA 2025": "đã đọc 12/20 trang dạng ảnh"} and out["errors"] == {} and out["read"] == 0
    assert AuditStore(tmp_path / "audit-opinions").read("AAA") is None  # half a reading is not kept as the report
    assert run(lambda d: ["Trách nhiệm của Kiểm toán viên"])["read"] == 1
