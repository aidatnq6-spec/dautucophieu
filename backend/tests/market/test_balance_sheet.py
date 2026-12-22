"""Bảng cân đối rút gọn (owner, 21/12/2026; docs/superpowers/specs/2026-12-21-bang-can-doi-rut-gon-design.md): the four blocks of the
lesson (vốn lưu động, công suất, nợ, vốn chủ) year by year with their share of total assets and change, nothing guessed."""

from investment_agent.market.balance_sheet import balance_summary

BN = 10**9


def year(**over):
    base = {"total_assets": 1000, "current_assets": 600, "cash": 100, "st_investments": 50, "receivables": 200, "inventory": 150,
            "ppe_net": 250, "ppe_lease_net": 0, "intangible_net": 10, "cip": 40, "property_net": 0, "lt_investments": 30, "goodwill": 20,
            "liabilities": 550, "current_liabilities": 400, "st_debt": 150, "payables_st": 120, "advances_st": 30, "long_liabilities": 150,
            "lt_debt": 100, "equity": 450, "charter_capital": 200, "share_premium": 50, "retained": 150, "minority_equity": 25,
            "minority_equity_outside": 0}
    base.update(over)
    return {k: None if v is None else str(v * BN) for k, v in base.items()}


def row(view, key):
    return next(r for r in view["dong"] if r["khoa"] == key)


def test_the_four_blocks_with_their_parts_share_and_change_owner_21_12_2026():
    record = {"years": {"2023": year(), "2024": year(), "2025": year(total_assets=1200, current_assets=700, cash=200, liabilities=650,
                                                                      current_liabilities=500, payables_st=220)}}
    view = balance_summary(record, so_nam=2)
    assert view["thieu"] is False and view["nam"] == ["2024", "2025"]
    ca = row(view, "current_assets")
    assert ca["ben"] == "tai_san" and ca["cap"] == 1 and ca["nhan"] == "Tài sản ngắn hạn (vốn lưu động)"
    assert ca["so"] == [600 * BN, 700 * BN] and ca["ty_trong"] == [60.0, 58.3]
    assert ca["thay_doi"] == [0, 100 * BN] and ca["thay_doi_pt"] == [0.0, 16.7]  # 2024 against 2023, kept though not shown
    assert row(view, "other_current")["so"] == [100 * BN, 100 * BN]  # 600 − (100 + 50 + 200 + 150); 700 − (200 + 50 + 200 + 150)
    assert row(view, "long_assets")["so"] == [400 * BN, 500 * BN]
    assert row(view, "fixed_assets")["so"] == [260 * BN, 260 * BN]  # tangible + finance lease + intangible
    assert row(view, "other_long")["so"] == [50 * BN, 150 * BN]  # less fixed assets, CIP, property, investments, goodwill (350)
    assert row(view, "other_current_liabilities")["so"] == [100 * BN, 100 * BN]
    eq = row(view, "equity_all")
    assert eq["so"] == [450 * BN, 450 * BN] and row(view, "minority")["so"] == [25 * BN, 25 * BN]
    assert row(view, "other_equity")["so"] == [25 * BN, 25 * BN]  # 450 − (200 + 50 + 150 + 25)
    assert row(view, "total_sources")["so"] == [1000 * BN, 1100 * BN]
    assert view["lech"] == [{"nam": "2025", "so": 100 * BN}]  # 1200 against 650 + 450: the source does not balance, said as it is
    assert [r["ben"] for r in view["dong"]].index("nguon_von") > [r["khoa"] for r in view["dong"]].index("total_assets")


def test_a_missing_part_leaves_its_line_and_the_rest_blank_never_guessed():
    view = balance_summary({"years": {"2025": year(inventory=None, cip=None, cip_old=35)}})
    assert row(view, "inventory")["so"] == [None] and row(view, "other_current")["so"] == [None]
    assert row(view, "cip")["so"] == [35 * BN]  # before 2015 construction in progress had another code
    assert row(view, "current_assets")["so"] == [600 * BN]
    assert row(view, "current_assets")["thay_doi"] == [None]


def test_before_2015_minority_interests_outside_equity_count_in_the_sources():
    view = balance_summary({"years": {"2014": year(equity=420, minority_equity=None, minority_equity_outside=30)}})
    assert row(view, "equity_all")["so"] == [450 * BN] and row(view, "minority")["so"] == [30 * BN]
    assert row(view, "total_sources")["so"] == [1000 * BN] and view["lech"] == []


def test_no_balance_sheet_says_why():
    assert balance_summary(None)["thieu"] is True
    out = balance_summary({"years": {"2025": {"total_assets": "1"}}})
    assert out["thieu"] is True and "tài sản ngắn hạn" in out["ly_do"]


def test_the_public_tool_reads_the_stored_statements_and_says_securities_firms_have_their_own_layout(tmp_path):
    import json
    from investment_agent.public_tools import PublicData
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "PVT.json").write_text(json.dumps({"symbol": "PVT", "source": "VNDirect", "years": {"2025": year()}}), encoding="utf-8")
    out = PublicData(tmp_path).can_doi_ke_toan("pvt")
    assert out["ma"] == "PVT" and out["nam"] == ["2025"] and "luu_y" in out and out["nguon"] == "VNDirect"
    (tmp_path / "statements-financial").mkdir()
    (tmp_path / "statements-financial" / "SSI.json").write_text(json.dumps({"kind": "securities", "years": {"2025": {"total_assets": "1"}}}), encoding="utf-8")
    assert PublicData(tmp_path).can_doi_ke_toan("SSI")["thieu"] is True and "chứng khoán" in PublicData(tmp_path).can_doi_ke_toan("SSI")["ly_do"]


def test_where_the_year_s_new_money_came_from_and_went_owner_21_12_2026():
    """Nguồn và sử dụng vốn: a rise in an asset or a fall in a liability uses money; a fall in an asset or a rise in a liability or
    equity provides it; the two sides are equal when the balance sheet balances."""
    from investment_agent.market.balance_sheet import sources_uses
    record = {"years": {"2024": year(), "2025": year(total_assets=1100, current_assets=600, cash=60, receivables=240, ppe_net=350,
                                                     liabilities=600, current_liabilities=420, payables_st=140, lt_debt=130, long_liabilities=180,
                                                     retained=200, equity=500)}}
    (y,) = sources_uses(record, so_nam=3)
    assert y["nam"] == "2025" and y["so_voi"] == "2024" and y["thieu"] == []
    assert [(i["khoa"], i["so"]) for i in y["su_dung"]] == [("fixed_assets", 100 * BN), ("receivables", 40 * BN)]
    assert y["su_dung"][0]["nhan"] == "Tăng Tài sản cố định (hữu hình, thuê tài chính, vô hình)" and y["su_dung"][0]["nhom"] == "cong_suat"
    assert [(i["khoa"], i["so"]) for i in y["nguon"]] == [("retained", 50 * BN), ("cash", 40 * BN), ("lt_debt", 30 * BN), ("payables_st", 20 * BN)]
    assert y["nguon"][1]["nhan"] == "Giảm Tiền và tương đương tiền" and y["nguon"][3]["nhom"] == "chiem_dung"
    assert y["tong_nguon"] == y["tong_su_dung"] == 140 * BN and y["nguon"][0]["ty_trong"] == 35.7
    assert y["tong_hop"] == {"von_luu_dong": 0, "cong_suat": 100 * BN, "no_vay": 30 * BN, "chiem_dung": 20 * BN, "loi_nhuan_giu_lai": 50 * BN,
                             "gop_von": 0}


def test_a_line_missing_in_either_year_is_named_and_the_totals_are_left_out():
    from investment_agent.market.balance_sheet import sources_uses
    (y,) = sources_uses({"years": {"2024": year(payables_st=None), "2025": year()}})
    assert "Phải trả người bán ngắn hạn" in y["thieu"] and y["tong_nguon"] is None and y["tong_su_dung"] is None
    assert sources_uses({"years": {"2025": year()}}) == []  # no year before to compare with


def bank_year(**over):
    base = {"total_assets": 2000, "bank_cash": 15, "sbv_deposits": 50, "interbank_assets": 390, "trading_securities": 5,
            "investment_securities": 165, "loans_net": 1300, "bank_lt_investments": 2, "bank_fixed_assets": 8, "bank_property": 0,
            "liabilities": 1800, "gov_sbv_debt": 80, "interbank_liabilities": 230, "customer_deposits": 1400, "valuable_papers": 25,
            "equity": 200, "charter_capital": 56, "share_premium": 5, "bank_funds": 37, "retained": 98, "minority_equity": 0}
    base.update(over)
    return {k: str(v * BN) for k, v in base.items()}


def test_a_bank_has_its_own_layout_owner_21_12_2026():
    """Bảng cân đối rút gọn ngân hàng (TT49): earning assets and the deposits, interbank money and papers behind them."""
    from investment_agent.market.balance_sheet import sources_uses
    record = {"kind": "bank", "years": {"2024": bank_year(), "2025": bank_year(total_assets=2200, loans_net=1500, customer_deposits=1580,
                                                                               liabilities=1980, retained=118, equity=220)}}
    view = balance_summary(record)
    assert view["mau"] == "ngan_hang" and "TT49" in view["ghi_chu"] and view["lech"] == []
    assert row(view, "securities")["so"] == [170 * BN, 170 * BN] and row(view, "bank_long")["so"] == [10 * BN, 10 * BN]
    assert row(view, "bank_other_all")["so"] == [65 * BN, 65 * BN]  # 2000 − (15 + 50 + 390 + 170 + 1300 + 10)
    assert row(view, "loans_net")["ty_trong"] == [65.0, 68.2] and row(view, "bank_other_liab_all")["so"] == [65 * BN, 65 * BN]
    assert row(view, "other_equity")["so"] == [4 * BN, 4 * BN]  # 200 − (56 + 5 + 37 + 98 + 0)
    (y,) = sources_uses(record)
    assert [(i["khoa"], i["so"]) for i in y["su_dung"]] == [("loans_net", 200 * BN)]
    assert [(i["khoa"], i["so"]) for i in y["nguon"]] == [("customer_deposits", 180 * BN), ("retained", 20 * BN)]
    assert y["tong_hop"]["cho_vay"] == 200 * BN and y["tong_hop"]["tien_gui"] == 180 * BN
    assert ["tien_gui", "tiền gửi khách hàng", "tai_tro"] in y["tong_hop_nhan"]


def test_a_bank_year_before_the_new_lines_were_read_says_so():
    out = balance_summary({"kind": "bank", "years": {"2025": {"total_assets": "1"}}})
    assert out["thieu"] is True and "tiền gửi khách hàng" in out["ly_do"]


def test_the_public_tool_gives_a_bank_its_own_layout(tmp_path):
    import json
    from investment_agent.public_tools import PublicData
    (tmp_path / "statements-financial").mkdir()
    (tmp_path / "statements-financial" / "VCB.json").write_text(json.dumps({"kind": "bank", "years": {"2024": bank_year(), "2025": bank_year()}}),
                                                                 encoding="utf-8")
    out = PublicData(tmp_path).can_doi_ke_toan("VCB")
    assert out["mau"] == "ngan_hang" and "cho vay khách hàng là sau dự phòng" in out["ghi_chu_nguon_su_dung"]


def sec_year(**over):
    base = {"total_assets": 735, "current_assets": 709, "cash": 2, "fvtpl": 424, "htm": 39, "sec_loans": 220, "afs": 6, "receivables": 17,
            "lt_investments": 16, "liabilities": 467, "current_liabilities": 466, "st_debt": 455, "sec_trade_payables": 2,
            "long_liabilities": 1, "lt_debt": 0, "equity": 268, "charter_capital": 196, "share_premium": 11, "retained": 58,
            "realized_profit": 60, "unrealized_profit": -2, "minority_equity": 1}
    base.update(over)
    return {k: str(v * BN) for k, v in base.items()}


def test_a_securities_firm_has_its_own_layout_owner_21_12_2026():
    """Bảng cân đối rút gọn công ty chứng khoán (TT334): FVTPL, HTM, margin loans and AFS, the borrowing behind them, and profit not yet
    realised apart from profit realised."""
    from investment_agent.market.balance_sheet import sources_uses
    record = {"kind": "securities", "years": {"2024": sec_year(), "2025": sec_year(total_assets=835, current_assets=809, sec_loans=320,
                                                                                    liabilities=567, current_liabilities=566, st_debt=555)}}
    view = balance_summary(record)
    assert view["mau"] == "chung_khoan" and "TT334" in view["ghi_chu"] and view["lech"] == []
    assert row(view, "sec_loans")["so"] == [220 * BN, 320 * BN] and row(view, "sec_loans")["nhan"] == "Cho vay (ký quỹ, ứng trước)"
    assert row(view, "sec_other_current")["so"] == [1 * BN, 1 * BN]  # 709 − (2 + 424 + 39 + 220 + 6 + 17)
    assert row(view, "sec_other_long")["so"] == [10 * BN, 10 * BN]  # 26 − 16
    assert row(view, "sec_other_current_liabilities")["so"] == [9 * BN, 9 * BN]
    assert row(view, "unrealized_profit")["so"] == [-2 * BN, -2 * BN]
    assert row(view, "sec_other_equity")["so"] == [2 * BN, 2 * BN]  # 268 − (196 + 11 + 60 − 2 + 1)
    (y,) = sources_uses(record)
    assert [(i["khoa"], i["so"]) for i in y["su_dung"]] == [("sec_loans", 100 * BN)]
    assert [(i["khoa"], i["so"]) for i in y["nguon"]] == [("st_debt", 100 * BN)]
    assert y["tong_hop"]["cho_vay"] == 100 * BN and y["tong_hop"]["no_vay"] == 100 * BN


def stock_event(title, ratio, day="2025-06-10", code="STOCKDIV"):
    return {"code": code, "kind": "issue", "title": title, "exright": day, "key_date": day, "ratio": ratio}


def test_a_stock_dividend_is_not_new_money_it_moves_back_to_retained_profit_owner_22_12_2026():
    """Vốn góp up exactly by the dividend's ratio (within 1%): the rise is retained profit turned into shares, not a contribution."""
    from investment_agent.market.balance_sheet import sources_uses
    record = {"years": {"2024": year(), "2025": year(charter_capital=300, retained=80, equity=480, total_assets=1030, cash=130, current_assets=630)}}
    events = [stock_event("Cổ tức bằng cổ phiếu - Trả cổ tức năm 2024, tỷ lệ 100:50", 0.5), stock_event("Cổ tức bằng tiền", None, code="DIVIDEND")]
    (y,) = sources_uses(record, events=events)
    assert y["tong_hop"]["gop_von"] == 0 and y["tong_hop"]["loi_nhuan_giu_lai"] == 30 * BN
    assert y["co_phieu_tu_von_chu"] == {"so": 100 * BN, "co_tuc": 100 * BN, "thuong": 0, "thuong_tu": None, "khop": True,
                                        "su_kien": [{"ten": "Cổ tức bằng cổ phiếu - Trả cổ tức năm 2024, tỷ lệ 100:50", "ngay": "2025-06-10", "ty_le": 0.5}],
                                        "ghi_chu": "Vốn góp tăng 100 tỷ là cổ tức bằng cổ phiếu 100 tỷ (chuyển từ LNST, không phải tiền góp mới: "
                                                   "tính lại vào lợi nhuận giữ lại)."}
    (plain,) = sources_uses(record)  # no events: the figures as the balance sheet gives them
    assert plain["tong_hop"]["gop_von"] == 100 * BN and plain["tong_hop"]["loi_nhuan_giu_lai"] == -70 * BN and plain["co_phieu_tu_von_chu"] is None


def test_bonus_shares_from_share_premium_already_net_out_and_from_funds_only_leave_the_contributions():
    from investment_agent.market.balance_sheet import sources_uses
    bonus = [stock_event("Thưởng cổ phiếu - Tỷ lệ 100:25", 0.25, code="KINDDIV")]
    premium = {"years": {"2024": year(), "2025": year(charter_capital=250, share_premium=0)}}
    (y,) = sources_uses(premium, events=bonus)
    assert y["tong_hop"]["gop_von"] == 0 and y["co_phieu_tu_von_chu"]["thuong_tu"] == "thang_du"
    assert "trong cùng nhóm góp vốn và thặng dư" in y["co_phieu_tu_von_chu"]["ghi_chu"]
    funds = {"years": {"2024": year(), "2025": year(charter_capital=250)}}  # the other equity (quỹ) down by as much
    (y,) = sources_uses(funds, events=bonus)
    assert y["tong_hop"]["gop_von"] == 0 and y["tong_hop"]["loi_nhuan_giu_lai"] == 0 and y["co_phieu_tu_von_chu"]["thuong_tu"] == "quy"


def test_a_rise_that_does_not_match_the_ratio_is_left_as_it_is_and_said_why():
    from investment_agent.market.balance_sheet import sources_uses
    record = {"years": {"2024": year(), "2025": year(charter_capital=350, share_premium=100, retained=80)}}
    (y,) = sources_uses(record, events=[stock_event("Cổ tức bằng cổ phiếu - tỷ lệ 100:50", 0.5)])
    assert y["tong_hop"]["gop_von"] == 200 * BN and y["co_phieu_tu_von_chu"]["khop"] is False and y["co_phieu_tu_von_chu"]["so"] is None
    assert y["co_phieu_tu_von_chu"]["ghi_chu"].startswith("Vốn góp tăng 150 tỷ, khác tỷ lệ 50% của cổ tức, thưởng bằng cổ phiếu trong năm")
    other_year = [stock_event("Cổ tức bằng cổ phiếu - tỷ lệ 100:50", 0.5, day="2024-06-10")]
    assert sources_uses(record, events=other_year)[0]["co_phieu_tu_von_chu"] is None


def test_a_dividend_and_a_bonus_on_the_same_day_are_on_the_same_base_and_split_by_their_ratios():
    """Read on the store (22/12/2026): a 30% dividend and a 31.5% bonus the same day raise vốn góp by 61.5%, not 1.3 x 1.315."""
    from investment_agent.market.balance_sheet import sources_uses
    record = {"years": {"2024": year(), "2025": year(charter_capital=300, share_premium=10, retained=100)}}
    events = [stock_event("Cổ tức bằng cổ phiếu - tỷ lệ 100:30", 0.3), stock_event("Thưởng cổ phiếu - Tỷ lệ 100:20", 0.2, code="KINDDIV")]
    (y,) = sources_uses(record, events=events)
    moved = y["co_phieu_tu_von_chu"]
    assert (moved["so"], moved["co_tuc"], moved["thuong"], moved["thuong_tu"]) == (100 * BN, 60 * BN, 40 * BN, "thang_du")
    assert y["tong_hop"]["gop_von"] == 0 and y["tong_hop"]["loi_nhuan_giu_lai"] == 10 * BN
    later = [stock_event("Cổ tức bằng cổ phiếu - tỷ lệ 100:25", 0.25, day="2025-03-01"), stock_event("Cổ tức bằng cổ phiếu - tỷ lệ 100:20", 0.2)]
    record = {"years": {"2024": year(), "2025": year(charter_capital=300, retained=50)}}  # 200 x 1.25 x 1.2 = 300
    (y,) = sources_uses(record, events=later)
    assert y["co_phieu_tu_von_chu"]["co_tuc"] == 100 * BN and y["tong_hop"]["gop_von"] == 0


def test_a_bank_s_funds_count_with_its_retained_profit_in_the_summary_owner_22_12_2026():
    """Các quỹ of a bank are set aside from its profit: the summary's retained profit takes them in, and bonus shares from them move back."""
    from investment_agent.market.balance_sheet import sources_uses
    record = {"kind": "bank", "years": {"2024": bank_year(), "2025": bank_year(total_assets=2220, loans_net=1520, customer_deposits=1580,
                                                                               liabilities=1980, bank_funds=47, retained=128, equity=240)}}
    (y,) = sources_uses(record)
    assert y["tong_hop"]["loi_nhuan_giu_lai"] == 40 * BN
    assert ["loi_nhuan_giu_lai", "lợi nhuận giữ lại (gồm các quỹ)", "tai_tro"] in y["tong_hop_nhan"]
    assert next(i for i in y["nguon"] if i["khoa"] == "bank_funds")["nhom"] == "loi_nhuan_giu_lai"
    bonus = {"kind": "bank", "years": {"2024": bank_year(), "2025": bank_year(charter_capital=70, bank_funds=23)}}
    (y,) = sources_uses(bonus, events=[stock_event("Thưởng cổ phiếu - Tỷ lệ 100:25", 0.25, code="KINDDIV")])
    assert y["tong_hop"]["gop_von"] == 0 and y["tong_hop"]["loi_nhuan_giu_lai"] == 0  # 14 from the funds, back where it came from
    assert y["co_phieu_tu_von_chu"]["ghi_chu"].endswith("không tính là góp vốn, tính lại vào lợi nhuận giữ lại).")
