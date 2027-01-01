"""du_no_cho_vay and day_mot_nam for Claude (owner, 01/01/2027): the Thị trường and Thống kê lịch sử blocks, from the store only."""
import json
from datetime import date, datetime, timedelta
from pathlib import Path

from investment_agent.market.series import SeriesStore
from investment_agent.public_tools import PublicData

REPO = Path(__file__).resolve().parents[2]


def closes(root, levels, first=date(2026, 1, 1)):
    days = [first + timedelta(days=i) for i in range(len(levels))]
    SeriesStore(root / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), str(v)) for d, v in zip(days, levels)])
    return [d.isoformat() for d in days]


def loans(root, **extra):
    stored = {"read_on": "2027-01-01", "conflicts": 0, "loans": {"2026-06-30": {"SSI": "80", "VND": "20"}, "2026-09-30": {"SSI": "100", "VND": "20"}},
              "equity": {"2026-06-30": {"SSI": "100", "VND": "100"}, "2026-09-30": {"SSI": "100", "VND": "100"}}, **extra}
    (root / "margin-loans.json").write_text(json.dumps(stored), encoding="utf-8")
    return stored


def test_loans_are_told_by_quarter_newest_first_and_name_no_firm(tmp_path):
    loans(tmp_path)
    out = PublicData(tmp_path).du_no_cho_vay()
    assert [q["cuoi_quy"] for q in out["quy"]] == ["2026-09-30", "2026-06-30"]
    assert out["quy"][0] == {"cuoi_quy": "2026-09-30", "so_cong_ty": 2, "cho_vay": "120", "cho_vay_tren_von_chu": "0.6000", "doi_so_quy_truoc": "0.2000", "vnindex_trong_quy": None}
    assert out["cho_vay_cao_nhat_tu_2021"] is True and out["dinh_ty_le"] == {"cuoi_quy": "2026-09-30", "cho_vay_tren_von_chu": "0.6000"}
    assert out["lay_luc"] == "2027-01-01" and out["quy_dang_cho"] is None and out["so_lech_khong_tinh"] == 0
    assert "SSI" not in json.dumps(out)
    assert len(PublicData(tmp_path).du_no_cho_vay(1)["quy"]) == 1


def test_each_deep_fall_of_the_index_stands_beside_the_ratio_known_at_its_top(tmp_path):
    loans(tmp_path)
    days = closes(tmp_path, [1000, 840, 1000, 840], date(2026, 7, 29))  # quarter 2 counts as known from 30/07
    out = PublicData(tmp_path).du_no_cho_vay(1)  # the falls do not shrink with so_quy
    assert out["dot_giam_tu_15"] == [
        {"dinh": days[2], "day": days[3], "muc_giam": "-0.1600", "da_ket_thuc": False, "ty_le_da_biet_luc_o_dinh": {"cuoi_quy": "2026-06-30", "cho_vay_tren_von_chu": "0.5000"}},
        {"dinh": days[0], "day": days[1], "muc_giam": "-0.1600", "da_ket_thuc": True, "ty_le_da_biet_luc_o_dinh": None}]
    assert "chưa thấy" in out["luu_y"] and "01/01/2027" in out["luu_y"]


def test_a_quarter_still_coming_in_is_named_and_not_counted(tmp_path):
    stored = loans(tmp_path)
    loans(tmp_path, loans={**stored["loans"], "2026-12-31": {"VND": "25"}})
    out = PublicData(tmp_path).du_no_cho_vay()
    assert out["quy_dang_cho"] == {"cuoi_quy": "2026-12-31", "so_cong_ty": 1} and out["quy"][0]["cuoi_quy"] == "2026-09-30"


def test_no_stored_loans_is_missing_with_its_reason(tmp_path):
    out = PublicData(tmp_path).du_no_cho_vay()
    assert out["thieu"] is True and "margin" not in out and "trong kho" in out["ly_do"]


def test_the_year_low_is_told_beside_usual_days_with_each_occasion(tmp_path):
    days = closes(tmp_path, [*[1000 + i % 2 for i in range(250)], 900, 918])
    out = PublicData(tmp_path).day_mot_nam()
    assert (out["ngay"], out["dong_cua"], out["day_1_nam"]) == (days[251], 918, {"ngay": days[250], "dong_cua": 900})
    assert out["cao_hon_day"] == 0.02 and out["so_voi_dinh_1_nam"] == -0.0829 and out["lan_nay_tu"] == days[250]
    assert [r["so_phien"] for r in out["bang"]] == [20, 60, 120, 250]
    assert out["bang"][0]["sau_day_1_nam"] == {"so_lan": 0, "so_lan_tang": 0, "trung_vi": None} and set(out["bang"][0]) == {"so_phien", "sau_day_1_nam", "ngay_thuong", "dang_giam_chua_thung_day"}
    assert out["so_lan_du_250_phien"] == 0 and out["so_lan_giam_them_hon_10"] == 0
    assert out["tung_lan"] == [{"ngay": days[250], "dong_cua": 900, "so_voi_dinh_1_nam": -0.1009, "giam_them_sau_nhat": 0.0, "giam_them_sau_bao_nhieu_phien": 0,
                                "du_250_phien": False, "sau_60_phien": None, "sau_250_phien": None}]


def test_under_a_year_of_closes_is_missing_with_its_reason(tmp_path):
    closes(tmp_path, [1000] * 30)
    assert PublicData(tmp_path).day_mot_nam() == {"thieu": True, "ly_do": "Chưa đủ một năm (250 phiên) giá đóng cửa VN-Index trong kho."}


def test_the_market_command_and_the_instructions_send_claude_to_both():
    skill = (REPO / "plugins/dautucophieu/skills/dautu-thitruong/SKILL.md").read_text(encoding="utf-8")
    project = (REPO / "docs/claude-project-instructions.md").read_text(encoding="utf-8")
    for text in (skill, project):
        assert "du_no_cho_vay" in text and "day_mot_nam" in text
