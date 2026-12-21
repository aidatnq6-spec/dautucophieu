"""Sự kiện vĩ mô → ngành (MAI buổi 5 mục 8, owner 21/12/2026): one macro variable, every chain it reaches, at which stage, good or bad."""

import json
from datetime import date

from investment_agent.market.leading import CUSTOMS_SERIES, MacroStore
from investment_agent.market.macro_impact import GROUPS, NOTE, OTHER, macro_impact
from investment_agent.market.value_chains import load_value_chains
from investment_agent.public_tools import PublicData


def chain(name, factors, status="approved", icb="Ngành"):
    return {"id": name, "name": name, "icb": icb, "status": status, "factors": factors}


def factor(indicator, stage="input", when_up="bad", weight="minor", status="bad", label=None, reading=None, missing=None, kind="series"):
    return {"id": indicator or "event", "label": label or f"Yếu tố {indicator}", "stage": stage, "kind": kind, "indicator": indicator,
            "indicator_label": f"Chỉ báo {indicator}", "when_up": when_up, "weight": weight, "status": status, "reading": reading,
            "missing": missing}


UP = {"direction": "up", "change": "0.0104", "kind": "ratio", "from": "2026-11-21", "date": "2026-12-21", "value": "26250", "stale": False}


def test_six_groups_in_the_lessons_order_and_every_measured_factor_lands_in_one():
    assert [g[0] for g in GROUPS] + [OTHER[0]] == ["lai_suat", "ty_gia", "gia_dau", "cau_trong_nuoc", "xuat_nhap_khau", "khac"]
    named = [i for _, _, ids in GROUPS for i in ids]
    assert len(named) == len(set(named))
    used = {f.indicator for c in load_value_chains().chains for f in c.factors if f.indicator}
    assert {"deposit_12m", "vn_interbank_on", "vn10y", "usd_vnd_vcb", "wti", "brent", "vn_ron95_price", "vn_retail_yoy",
            "vn_public_invest_yoy", "vn_credit_ytd", "vn_fdi_disbursed_yoy", "vnindex_value"} <= used


def test_a_group_lists_each_chain_it_reaches_heaviest_first_with_counts():
    chains = [chain("Thép", [factor("usd_vnd_vcb", weight="minor", reading=UP), factor("com_iron_ore", weight="major", status="neutral")]),
              chain("Dệt may", [factor("usd_vnd_vcb", stage="output", when_up="good", status="good", reading=UP)], status="draft"),
              chain("Bán lẻ", [factor("usd_vnd_vcb", weight="major", reading=UP), factor(None, kind="event", status="event")])]
    out = macro_impact(chains)
    fx = next(g for g in out["nhom"] if g["id"] == "ty_gia")
    assert [r["chuoi"] for r in fx["dong"]] == ["Bán lẻ", "Dệt may", "Thép"]
    first = fx["dong"][0]
    assert {k: first[k] for k in ("khau", "khi_tang", "trong_so", "chieu", "tac_dong", "da_duyet")} == {
        "khau": "dau_vao", "khi_tang": "xau", "trong_so": "chinh", "chieu": "tang", "tac_dong": "xau", "da_duyet": True}
    assert first["so_moi_nhat"] == {"ngay": "2026-12-21", "gia_tri": "26250"} and first["thay_doi"] == "0.0104"
    assert fx["dong"][1]["da_duyet"] is False and fx["dem"] == {"tot": 1, "xau": 2, "trung_tinh": 0, "chua_danh_gia": 0}
    # the rest falls under Khác; events name no series and are left out
    other = next(g for g in out["nhom"] if g["id"] == "khac")
    assert [r["ma_chi_bao"] for r in other["dong"]] == ["com_iron_ore"] and "reading" not in first


YOY3 = {"direction": "down", "change": "-0.1939", "kind": "yoy_3m", "from": "2025-09-30", "date": "2026-11-30", "value": "149763", "stale": False}


def test_customs_series_have_their_own_group_with_the_three_month_comparison_owner_21_12_2026():
    """Hải quan's monthly trade figures leave Khác for Xuất nhập khẩu (Hải quan): read as Chuỗi giá trị reads them, 3 months on a year before."""
    group = next(g for g in GROUPS if g[0] == "xuat_nhap_khau")
    assert group[1] == "Xuất nhập khẩu (Hải quan)" and set(group[2]) == set(CUSTOMS_SERIES)
    chains = [chain("Cao su tự nhiên", [factor("vn_export_rubber_qty", stage="output", when_up="good", status="bad", reading=YOY3),
                                        factor("com_rubber", stage="output", when_up="good", status="good", weight="major", reading=UP)])]
    out = macro_impact(chains)
    trade = next(g for g in out["nhom"] if g["id"] == "xuat_nhap_khau")
    other = next(g for g in out["nhom"] if g["id"] == "khac")
    assert [r["ma_chi_bao"] for r in trade["dong"]] == ["vn_export_rubber_qty"] and [r["ma_chi_bao"] for r in other["dong"]] == ["com_rubber"]
    row = trade["dong"][0]
    assert row["chieu"] == "giam" and row["tac_dong"] == "xau" and trade["dem"]["xau"] == 1
    assert row["so_sanh_dai"] == "tổng 3 tháng gần nhất (đến 2026-11-30) so với cùng 3 tháng năm trước (từ 2025-09-30)"
    assert "1 tháng" in NOTE and "3 tháng" in NOTE and "Hải quan" in NOTE


def test_a_missing_reading_says_why_and_the_page_gets_the_raw_reading():
    gone = {"reason": "no_prior_year", "max_age_days": 100}
    out = macro_impact([chain("Ngân hàng", [factor("vn_credit_ytd", stage="output", when_up="good", status="unknown", missing=gone)])],
                       with_reading=True)
    row = next(g for g in out["nhom"] if g["id"] == "cau_trong_nuoc")["dong"][0]
    assert row["tac_dong"] == "chua_danh_gia" and row["thieu"] == "chưa có số cùng kỳ năm trước"
    assert row["reading"] is None and row["missing"] == gone


def test_claude_gets_one_group_or_all_with_tickers_and_companies_hidden(tmp_path):
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"symbols": ["HAH", "PVT"]}}), encoding="utf-8")
    MacroStore(tmp_path).upsert("usd_vnd_vcb", [(date(2026, 11, 20), "25980"), (date(2026, 12, 21), "26250")], entry="auto")
    data = PublicData(tmp_path)
    out = data.su_kien_vi_mo("ty_gia", today=date(2026, 12, 21))
    assert [g["id"] for g in out["nhom"]] == ["ty_gia"] and out["nhom"][0]["dong"] and "nguon" in out and "luu_y" in out
    assert {r["tac_dong"] for r in out["nhom"][0]["dong"]} <= {"tot", "xau"}
    every = data.su_kien_vi_mo(today=date(2026, 12, 21))
    text = json.dumps(every, ensure_ascii=False)
    assert len(every["nhom"]) == 6 and "(HAH)" not in text and "(PVT)" not in text and "[mã]" in text and "reading" not in text
    assert data.su_kien_vi_mo("lam_phat")["thieu"] is True
