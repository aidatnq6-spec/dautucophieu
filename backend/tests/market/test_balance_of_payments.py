"""Cán cân thanh toán và dự trữ (MAI buổi 4, spec 2026-12-20): NHNN's latest quarter, IMF's earlier ones and the monthly reserves."""
from datetime import date, timedelta

import pytest

from investment_agent.market.balance_of_payments import (IMF_BOP, IMF_RESERVES, SBV_BOP, BopStore, bop_sync, parse_imf_bop, parse_imf_reserves,
                                                         parse_sbv_bop)
from investment_agent.market.leading import MacroError

ROWS = [("A. Cán cân vãng lai", "", "908"), ("", "Hàng hóa: Xuất khẩu f.o.b", "167575"), ("", "Hàng hóa: Nhập khẩu f.o.b", "162044"), ("", "Hàng hóa (ròng)", "5531"),
        ("", "Dịch vụ: Nhập khẩu", "11822"), ("", "Dịch vụ (ròng)", "-3115"), ("", "Thu nhập đầu tư (ròng)", "-6595"), ("", "Chuyển giao vãng lai (ròng)", "5087"),
        ("B. Cán cân vốn", "", "0"), ("", "Tổng cán cân vãng lai và cán cân vốn", "908"), ("C. Cán cân tài chính", "", "2346"),
        ("", "Đầu tư trực tiếp (ròng)", "6153"), ("", "Đầu tư gián tiếp (ròng)", "-620"), ("", "Đầu tư khác (ròng)", "-3187"),
        ("D. Lỗi và Sai sót", "", "-2809"), ("E. Cán cân tổng thể", "", "445")]
PAGE = ("<table><tr><td>menu</td></tr></table><div class='title'>\n Quý III NĂM 2026 </div><div>Đơn vị: Triệu USD</div><table>"
        + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in ROWS) + "</table>")
Q3 = {"vang_lai": "908", "hang_hoa": "5531", "dich_vu": "-3115", "thu_nhap_dau_tu": "-6595", "chuyen_giao": "5087", "von": "0", "tai_chinh": "2346",
      "truc_tiep": "6153", "gian_tiep": "-620", "khac": "-3187", "loi_sai_sot": "-2809", "tong_the": "445", "nhap_khau": "173866"}


def series(entry, indicator, *values, unit="USD", freq="Q", start=("2026-Q1", "2026-Q2")):
    obs = "".join(f'<Obs TIME_PERIOD="{p}" OBS_VALUE="{v}"/>' for p, v in zip(start, values))
    return f'<Series COUNTRY="VNM" BOP_ACCOUNTING_ENTRY="{entry}" INDICATOR="{indicator}" UNIT="{unit}" FREQUENCY="{freq}">{obs}</Series>'


# Vietnam's first two quarters of 2026 as IMF gives them; IMF writes the financial account the other way round (assets less liabilities)
IMF = "<D>" + "".join(series(*s) for s in [
    ("NETCD_T", "CAB", "2207000000", "-11101000000"), ("NETCD_T", "CKAB", "2207000000", "-11101000000"), ("NETCD_T", "G", "2434000000", "-5497000000"), ("NETCD_T", "S", "-1970000000", "-3570000000"),
    ("NETCD_T", "IN1", "-1444000000", "-5656000000"), ("NETCD_T", "IN2", "3187000000", "3622000000"), ("DB_T", "GS", "131645000000", "160891000000"),
    ("NNAFANIL_T", "D_F", "-4180000000", "-5900000000"), ("NNAFANIL_T", "P_F", "1399000000", "1505000000"), ("NNAFANIL_T", "O_F", "2017000000", "2496000000"),
    ("NETCD_T", "EO", "-4049000000", "9283000000"), ("A_T", "R_F", "-1078000000", "81000000")]) + "</D>"
RESERVES = ('<D><Series COUNTRY="VNM" INDICATOR="RXF11_REVS" UNIT="USD" FREQUENCY="M"><Obs TIME_PERIOD="2026-M07" OBS_VALUE="84767086005.8"/>'
            '<Obs TIME_PERIOD="2026-M08" OBS_VALUE="84614388002.1"/></Series>'
            '<Series COUNTRY="VNM" INDICATOR="RXF11_REVS" UNIT="XDR" FREQUENCY="M"><Obs TIME_PERIOD="2026-M08" OBS_VALUE="61813010409.6"/></Series></D>')


def test_the_state_banks_latest_quarter_is_read_as_published():
    assert parse_sbv_bop(PAGE) == {"2026-Q3": Q3}


@pytest.mark.parametrize("bad", ["", PAGE.replace("Quý III", "Kỳ"), PAGE.replace("Triệu USD", "Tỷ USD"), PAGE.replace("E. Cán cân tổng thể", "E. Khác"),
                                 PAGE.replace(">-2809<", ">2809<"), PAGE.replace(">-2809<", "><")])
def test_a_page_without_the_quarter_the_unit_a_line_or_a_sum_that_holds_is_refused(bad):
    with pytest.raises(MacroError):
        parse_sbv_bop(bad)


def test_imf_gives_the_earlier_quarters_with_the_financial_account_in_the_state_banks_sign():
    got = parse_imf_bop(IMF)
    assert list(got) == ["2026-Q1", "2026-Q2"]
    assert got["2026-Q2"] == {"vang_lai": "-11101", "hang_hoa": "-5497", "dich_vu": "-3570", "thu_nhap_dau_tu": "-5656", "chuyen_giao": "3622", "von": "0",
                              "tai_chinh": "1899", "truc_tiep": "5900", "gian_tiep": "-1505", "khac": "-2496", "loi_sai_sot": "9283", "tong_the": "81",
                              "nhap_khau": "160891"}


def test_an_imf_quarter_missing_a_line_or_whose_sum_does_not_hold_is_left_out_and_none_left_is_an_error():
    assert list(parse_imf_bop(IMF.replace('"9283000000"', '"1283000000"'))) == ["2026-Q1"]
    with pytest.raises(MacroError):
        parse_imf_bop("<D/>")


def test_the_reserves_are_the_monthly_dollars_without_gold():
    assert parse_imf_reserves(RESERVES) == {"2026-07": "84767", "2026-08": "84614"}
    with pytest.raises(MacroError):
        parse_imf_reserves("<D/>")


def test_the_state_bank_is_asked_once_a_day_and_imf_once_a_week(tmp_path):
    store, asked, pages = BopStore(tmp_path), [], {SBV_BOP: PAGE, IMF_BOP: IMF, IMF_RESERVES: RESERVES}

    def get(url):
        asked.append(url)
        return pages[url]
    from datetime import datetime

    from investment_agent.market.leading import VN
    today = datetime.now(VN).date()
    assert bop_sync(store, get=get, today=today) == bop_sync(store, get=get, today=today) == "ok"
    assert asked == [SBV_BOP, IMF_BOP, IMF_RESERVES]
    assert {q: v["nguon"] for q, v in store.read()["quarters"].items()} == {"2026-Q1": "IMF", "2026-Q2": "IMF", "2026-Q3": "NHNN"}
    assert store.read()["reserves"]["2026-08"] == "84614"
    bop_sync(store, get=get, today=today + timedelta(days=1))
    assert asked[3:] == [SBV_BOP]
    bop_sync(store, get=get, today=today + timedelta(days=7))
    assert asked[4:] == [SBV_BOP, IMF_BOP, IMF_RESERVES]


def test_a_quarter_imf_has_later_replaces_the_state_banks_and_the_state_bank_never_takes_it_back(tmp_path):
    store = BopStore(tmp_path)
    store.add_quarters({"2026-Q3": Q3}, "NHNN")
    store.add_quarters({"2026-Q3": {**Q3, "tong_the": "450"}}, "IMF")
    store.add_quarters({"2026-Q3": Q3}, "NHNN")
    assert (store.read()["quarters"]["2026-Q3"]["tong_the"], store.read()["quarters"]["2026-Q3"]["nguon"]) == ("450", "IMF")


def test_a_failing_source_keeps_the_others_and_is_late_while_the_stored_quarter_is_recent(tmp_path):
    from investment_agent import cli
    store = BopStore(tmp_path)

    def get(url):
        if url == SBV_BOP:
            raise OSError("403")
        return {IMF_BOP: IMF, IMF_RESERVES: RESERVES}[url]
    assert cli._macro_late(tmp_path, {"bop": "error:OSError"}, []) == ([], ["bop"])
    assert bop_sync(store, get=get, today=date(2026, 12, 20)) == "error:OSError"
    assert len(store.read()["quarters"]) == 2 and "sbv_read_at" not in store.read()
    recent = f"{date.today().year}-Q{(date.today().month - 1) // 3 + 1}"
    store.add_quarters({recent: Q3}, "NHNN")
    assert cli._macro_late(tmp_path, {"bop": "error:OSError"}, []) == (["bop"], [])
