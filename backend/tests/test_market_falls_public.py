"""muc_roi_ca_san and ma_roi_sau for Claude (owner, 01/01/2027): Mức rơi của cả sàn and Mã đã rơi sâu, from the price store only."""
import json
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from investment_agent.domain import deep_stocks as deep
from investment_agent.domain import market_falls as falls
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore
from investment_agent.public_tools import PublicData

REPO = Path(__file__).resolve().parents[2]
TODAY = date(2027, 1, 15)
DAYS = [date(2027, 1, 14) - timedelta(days=i) for i in range(600)][::-1]


@pytest.fixture
def floor(tmp_path, monkeypatch):
    for f in (falls.market_falls, deep.deep_stocks):
        monkeypatch.setattr(f, "__kwdefaults__", {"min_tickers": 1})
    level = [1000] * 250 + [840] * 5 + [1000] * 344 + [800]
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), str(v)) for d, v in zip(DAYS, level)])
    store = PriceHistoryStore(tmp_path)
    for s in ("AAA", "HNX"):
        store.save(s, {"fetched_at": "2027-01-14T13:00:00+00:00", "closes": [[d.isoformat(), str(v)] for d, v in zip(DAYS, [10] * 250 + [6, 4] + [9] * 347 + [5])]})
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"joined": {"HNX": "2026-12-28"}}}), encoding="utf-8")
    return PublicData(tmp_path)


def test_the_floors_fall_today_stands_beside_the_lows_and_names_no_ticker(floor):
    out = floor.muc_roi_ca_san(today=TODAY)
    assert out["phien_gan_nhat"] == {"ngay": "2027-01-14", "vnindex_so_voi_dinh_1_nam": -0.2, "so_ma": 1, "ma_dung_giua": -0.4444, "ty_le_giam_tu_30": 1.0, "ty_le_giam_tu_50": 0.0, "ty_le_giam_tu_70": 0.0}
    assert out["cac_day"][0] == {**out["phien_gan_nhat"], "dot_giam_da_ket_thuc": False} and len(out["cac_day"]) == 2
    assert out["so_ma_chua_du_phien"] == 1
    assert out["giam_sat_san"]["phien_gan_nhat"] == {"ngay": "2027-01-14", "so_ma": 2, "tren_tong": 2}
    assert out["giam_sat_san"]["so_phien_tu_10_phan_tram_theo_nam"][0] == {"nam": "2027", "so_phien": 1}
    assert "AAA" not in json.dumps(out)


def test_the_deep_tickers_come_in_three_groups_for_both_ways_and_one_ticker_when_asked(floor):
    out = floor.ma_roi_sau(today=TODAY)
    assert [g["nhom"] for g in out["mua_mot_lan"]["nhom"]] == ["giam_duoi_30", "giam_30_den_duoi_50", "giam_tu_50"]
    assert out["mua_mot_lan"]["nhom"][1] == {"nhom": "giam_30_den_duoi_50", "so_luot": 1, "trung_vi": 0.5, "ty_le_tang_tu_50": 1.0, "ty_le_co_luc_mat_them_tu_30": 1.0}
    assert out["tung_dot"][0]["ngay_mua"] == DAYS[250].isoformat() and out["dot_chua_du_250_phien"] == [DAYS[599].isoformat()]
    assert out["roi_sau_hon_thi_hay_mat_them_hon"] is None and "ma" not in out
    assert "ROE" in out["luu_y"] and "nợ vay" in out["luu_y"] and "01/01/2027" in out["luu_y"]
    one = floor.ma_roi_sau("aaa", today=TODAY)
    assert one["ma"] == {"ma": "AAA", "ngay": "2027-01-14", "so_voi_dinh_1_nam": -0.4444, "nhom": "giam_30_den_duoi_50", "vnindex_so_voi_dinh_1_nam": -0.2, "ty_le_co_luc_mat_them_tu_30": 1.0}


def test_a_ticker_that_cannot_be_measured_says_why_beside_the_groups(floor):
    short = floor.ma_roi_sau("HNX", today=TODAY)
    assert short["ma"]["thieu"] is True and "200 phiên" in short["ma"]["ly_do"] and short["mua_mot_lan"]
    assert floor.ma_roi_sau("A-A", today=TODAY)["thieu"] is True


def test_an_empty_store_is_missing_with_its_reason(tmp_path):
    for out in (PublicData(tmp_path).muc_roi_ca_san(today=TODAY), PublicData(tmp_path).ma_roi_sau(today=TODAY)):
        assert out["thieu"] is True and "kho" in out["ly_do"].lower()


def test_the_commands_and_the_instructions_send_claude_to_both():
    read = lambda p: (REPO / p).read_text(encoding="utf-8")  # noqa: E731
    for text in (read("plugins/dautucophieu/skills/dautu-thitruong/SKILL.md"), read("docs/claude-project-instructions.md")):
        assert "muc_roi_ca_san" in text and "ma_roi_sau" in text
