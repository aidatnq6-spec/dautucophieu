"""chien_su for Claude (owner, 02/01/2027): the Chiến sự block of Vĩ mô from the stored files, with gold and Bitcoin read live as on
the page (owner, same day)."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from investment_agent.market import war_board
from investment_agent.market.series import SeriesStore
from investment_agent.public_tools import PublicData

VN = timezone(timedelta(hours=7))
NOW = datetime(2027, 1, 3, 9, 0, tzinfo=VN)


def item(n, source, hour, kinds):
    return {"title": f"Tin {n}", "url": f"https://example.com/{n}", "source": source, "published": f"2027-01-03T{hour:02d}:00:00+07:00", "kinds": kinds}


def no_answer(url):
    raise OSError("offline")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(war_board, "fetch_live", no_answer)
    war_board._live.clear()


@pytest.fixture
def war(tmp_path):
    (tmp_path / "war-news.json").write_text(json.dumps({"read_at": "2027-01-03T08:55:00+07:00", "unread": ["Báo C"], "items": [
        item(1, "Báo A", 2, ["shipping"]), item(2, "Báo B", 4, ["shipping"]), item(3, "Báo A", 7, ["ceasefire"])]}), encoding="utf-8")
    measure = {"n": 20, "excess": "-0.0400", "above": 1, "clear": True}
    way = {"shocks": 26, "rows": [{"id": "sector", "week": measure, "month": None}, {"id": "GAS", "week": measure, "month": measure}]}
    (tmp_path / "oil-shocks.json").write_text(json.dumps({"month": "2027-01", "version": 1, "to": "2026-12-29", "up": way, "down": way,
                                                          "others": {"tests": 68, "beyond": 6, "as_many": "0.154"}}), encoding="utf-8")
    SeriesStore(tmp_path / "trend-sources").upsert("GOLD-1d", [(datetime(2026, 12, 31), "4000"), (datetime(2027, 1, 2), "4100")])
    return PublicData(tmp_path)


def test_headlines_come_newest_first_with_how_many_papers_carried_the_kind(war):
    out = war.chien_su(now=NOW)
    assert [t["tieu_de"] for t in out["tin"]] == ["Tin 3", "Tin 2", "Tin 1"] and out["tong_so_tin"] == 3
    assert out["tin"][1] == {"tieu_de": "Tin 2", "bao": "Báo B", "dang_luc": "2027-01-03T04:00:00+07:00", "link": "https://example.com/2",
                             "loai": [{"ten": "Hormuz và tàu dầu", "so_bao": 2}]}
    assert out["doc_tin_luc"] == "2027-01-03T08:55:00+07:00" and out["qua_30_phut_chua_doc"] is False and out["bao_khong_doc_duoc"] == ["Báo C"]
    few = war.chien_su(1, now=NOW)
    assert len(few["tin"]) == 1 and few["tong_so_tin"] == 3
    assert war.chien_su(now=NOW + timedelta(hours=1))["qua_30_phut_chua_doc"] is True


def test_prices_stand_against_the_last_day_before_the_war_and_a_missing_one_says_why(war):
    prices = {p["ten"]: p for p in war.chien_su(now=NOW)["gia"]}
    assert prices["Vàng thế giới"] == {"ten": "Vàng thế giới", "don_vi": "USD/oz", "truoc_01_01_2027": {"ngay": "2026-12-31", "gia": "4000"},
                                       "moi_nhat": {"ngay": "2027-01-02", "gia": "4100", "truc_tiep": False}, "thay_doi": "0.0250"}
    brent = prices["Dầu Brent"]
    assert brent["thay_doi"] is None and brent["moi_nhat"] is None and brent["ly_do"] == "Chưa có số trong kho"


def test_the_oil_group_comes_with_clear_marks_and_the_other_sectors_count(war):
    oil = war.chien_su(now=NOW)["nhom_dau_khi"]
    assert oil["so_den"] == "2026-12-29" and oil["dau_giam_manh"]["so_lan"] == 26
    assert oil["dau_giam_manh"]["dong"][0] == {"ten": "Ngành Dầu khí", "tuan_dau_chay": {"so_lan": 20, "chenh_so_voi_san": "-0.0400", "so_lan_hon_san": 1, "ro": True},
                                               "den_20_phien_sau": None}
    assert oil["dau_tang_manh"]["dong"][1]["ten"] == "GAS"
    assert oil["nganh_khac"] == {"so_phep_do": 68, "so_phep_do_ro": 6, "ty_le_ngau_nhien_cung_co": "0.154"}


def test_each_absent_part_says_why_and_the_rest_still_comes(war, tmp_path):
    (tmp_path / "oil-shocks.json").unlink()
    (tmp_path / "war-news.json").unlink()
    out = war.chien_su(now=NOW)
    assert out["nhom_dau_khi"]["thieu"] is True and out["nhom_dau_khi"]["ly_do"]
    assert out["tin"] == [] and "chưa đọc" in out["ly_do_khong_co_tin"].lower() and out["doc_tin_luc"] is None
    assert any(p["thay_doi"] for p in out["gia"])


def test_an_empty_store_is_missing_with_its_reason(tmp_path):
    out = PublicData(tmp_path).chien_su(now=NOW)
    assert out["thieu"] is True and out["ly_do"]


def test_gold_and_bitcoin_are_read_live_and_asked_at_most_once_a_minute(war, monkeypatch):
    asked = []
    monkeypatch.setattr(war_board, "fetch_live", lambda url: asked.append(url) or json.dumps({"last": "4400"}))
    gold = next(p for p in war.chien_su(now=NOW)["gia"] if p["ten"] == "Vàng thế giới")
    assert gold["moi_nhat"] == {"ngay": NOW.isoformat(), "gia": "4400", "truc_tiep": True} and gold["thay_doi"] == "0.1000"
    war.chien_su(now=NOW + timedelta(seconds=30))
    assert len(asked) == 2 and all("coinbase" in u for u in asked)  # gold and Bitcoin, once each
    war.chien_su(now=NOW + timedelta(seconds=61))
    assert len(asked) == 4
