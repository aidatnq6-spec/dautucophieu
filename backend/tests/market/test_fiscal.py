"""Tài khóa (MAI buổi 3, owner 19/12/2026): budget revenue, spending and budget investment since January from Cục Thống kê's monthly reports.
Made-up figures in the reports' own wordings."""

import json
from datetime import date, datetime, timedelta, timezone

import pytest

from investment_agent.market.fiscal import FiscalStore, fiscal_sync, parse_fiscal
from investment_agent.market.leading import VN, MacroError


def report(title, body):
    return {"date": "2026-12-03T09:00:00", "title": {"rendered": title}, "content": {"rendered": f"<p>{body}</p>"}}


NOVEMBER = report("Báo cáo tình hình kinh tế &#8211; xã hội tháng Mười Một và 11 tháng năm 2026",
                  "Vốn đầu tư thực hiện từ nguồn ngân sách nhà nước tháng Mười Một ước đạt 100,3 nghìn tỷ đồng, tăng 9,9% so với cùng kỳ năm trước. "
                  "Tính chung mười một tháng năm 2026, vốn đầu tư thực hiện từ nguồn ngân sách nhà nước ước đạt 900,5 nghìn tỷ đồng, bằng 70,4% kế hoạch "
                  "năm và tăng 15,1% so với cùng kỳ năm trước (cùng kỳ năm 2025 bằng 72,8% và tăng 31,0%). Tổng thu ngân sách nhà nước tháng Mười Một ước "
                  "đạt 200,5 nghìn tỷ đồng. Lũy kế tổng thu ngân sách nhà nước mười một tháng năm 2026 ước đạt 2.600,0 nghìn tỷ đồng, bằng 103,7% dự toán "
                  "năm và tăng 8,1% so với cùng kỳ năm trước. Tổng chi ngân sách nhà nước tháng Mười Một ước đạt 240,7 nghìn tỷ đồng. Tính chung mười một "
                  "tháng năm 2026, chi ngân sách nhà nước ước đạt 2.300,4 nghìn tỷ đồng, bằng 72,0% dự toán năm và tăng 12,0% so với cùng kỳ năm trước.")
JUNE = report("Báo cáo tình hình kinh tế – xã hội Quý II và sáu tháng đầu năm 2026",
              "Tổng thu ngân sách Nhà nước tháng Sáu ước đạt 205,0 nghìn tỷ đồng, lũy kế tổng thu ngân sách Nhà nước sáu tháng đầu năm 2026 đạt 1.500,2 "
              "nghìn tỷ đồng, bằng 60,0% dự toán năm và tăng 17,4% so với cùng kỳ năm trước. Tổng chi ngân sách Nhà nước tháng Sáu ước đạt gần 292,3 "
              "nghìn tỷ đồng; lũy kế sáu tháng đầu năm 2026 đạt 1.100,1 nghìn tỷ đồng, bằng 35,4% dự toán năm và giảm 0,5% so với cùng kỳ năm trước.")
JANUARY = report("Báo cáo tình hình kinh tế – xã hội tháng Một năm 2026",
                 "Tổng thu ngân sách Nhà nước tháng 01/2026 ước đạt 350,7 nghìn tỷ đồng, bằng 14,0% dự toán năm và tăng 20,4% so với cùng kỳ năm trước. "
                 "Tổng chi ngân sách Nhà nước tháng 01/2026 ước đạt 160,0 nghìn tỷ đồng. Trong đó, chi thường xuyên đạt 100,0 nghìn tỷ đồng, bằng 8,8% dự toán "
                 "năm và tăng 18,8% so với cùng kỳ năm trước.")
PRESS = report("Thông cáo báo chí tình hình kinh tế – xã hội quý III và 9 tháng năm 2026", NOVEMBER["content"]["rendered"])
PAGE = json.dumps([NOVEMBER, PRESS, JUNE, JANUARY])


def test_each_monthly_report_gives_the_figures_since_january():
    got = parse_fiscal(PAGE)
    assert sorted(got) == ["2026-01-31", "2026-06-30", "2026-11-30"]  # the press release is not read
    assert got["2026-11-30"] == {
        "thu": "2600", "thu_du_toan": "103.7", "thu_cung_ky": "8.1", "chi": "2300.4", "chi_du_toan": "72", "chi_cung_ky": "12",
        "dau_tu": "900.5", "dau_tu_ke_hoach": "70.4", "dau_tu_cung_ky": "15.1", "dau_tu_ke_hoach_nam_truoc": "72.8"}
    assert got["2026-06-30"] == {"thu": "1500.2", "thu_du_toan": "60", "thu_cung_ky": "17.4", "chi": "1100.1", "chi_du_toan": "35.4", "chi_cung_ky": "-0.5"}


def test_a_part_of_spending_is_never_taken_for_the_total():
    assert parse_fiscal(PAGE)["2026-01-31"] == {"thu": "350.7", "thu_du_toan": "14", "thu_cung_ky": "20.4"}


def test_separate_accents_read_the_same_and_no_figures_is_an_error():
    import unicodedata
    assert parse_fiscal(json.dumps([{**NOVEMBER, "content": {"rendered": unicodedata.normalize("NFD", NOVEMBER["content"]["rendered"])}}]))["2026-11-30"]["chi"] == "2300.4"
    with pytest.raises(MacroError):
        parse_fiscal(json.dumps([PRESS]))


def test_the_store_keeps_months_the_page_no_longer_lists_and_is_read_once_a_day(tmp_path):
    store, asked = FiscalStore(tmp_path), []
    today = datetime.now(VN).date()
    assert store.months() == {} and fiscal_sync(store, get=lambda url: "[]", today=today) == "error:MacroError"

    def get(url):
        asked.append(url)
        return PAGE if len(asked) == 1 else json.dumps([NOVEMBER])
    assert fiscal_sync(store, get=get, today=today) == "ok" and fiscal_sync(store, get=get, today=today) == "ok"
    assert len(asked) == 1
    assert fiscal_sync(store, get=get, today=today + timedelta(days=1)) == "ok"
    assert len(asked) == 2 and sorted(store.months()) == ["2026-01-31", "2026-06-30", "2026-11-30"]


def test_macro_sync_reads_the_budget_too_and_calls_it_late_only_while_the_stored_month_stands(tmp_path):
    import inspect

    from investment_agent import cli
    assert "fiscal_sync" in inspect.getsource(cli._macro_extras)
    assert cli._macro_late(tmp_path, {"fiscal": "error:ConnectError"}, []) == ([], ["fiscal"])
    month = (datetime.now(timezone.utc).date() - timedelta(days=40)).isoformat()
    FiscalStore(tmp_path).upsert({month: {"chi": "1"}})
    assert cli._macro_late(tmp_path, {"fiscal": "error:ConnectError"}, []) == (["fiscal"], [])
    assert date.fromisoformat(month)
