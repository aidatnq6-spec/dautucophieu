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


def test_the_public_tool_reads_the_stored_statements_and_says_banks_have_their_own_layout(tmp_path):
    import json
    from investment_agent.public_tools import PublicData
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "PVT.json").write_text(json.dumps({"symbol": "PVT", "source": "VNDirect", "years": {"2025": year()}}), encoding="utf-8")
    out = PublicData(tmp_path).can_doi_ke_toan("pvt")
    assert out["ma"] == "PVT" and out["nam"] == ["2025"] and "luu_y" in out and out["nguon"] == "VNDirect"
    (tmp_path / "statements-financial").mkdir()
    (tmp_path / "statements-financial" / "VCB.json").write_text("{}", encoding="utf-8")
    assert PublicData(tmp_path).can_doi_ke_toan("VCB")["thieu"] is True and "ngân hàng" in PublicData(tmp_path).can_doi_ke_toan("VCB")["ly_do"]
