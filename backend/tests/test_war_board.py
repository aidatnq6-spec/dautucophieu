"""Khối Chiến sự ở Vĩ mô (spec 2027-01-02-nhac-chien-su-design.md, bước 2)."""

import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from investment_agent.market.leading import MacroStore
from investment_agent.market.series import SeriesStore
from investment_agent.market.war_board import keep_headlines, war_view

VN = ZoneInfo("Asia/Ho_Chi_Minh")
NOW = datetime(2027, 1, 2, 16, 0, tzinfo=VN)


def item(source, at, title="Mỹ tấn công Iran", kinds=("iran_hit",), url=None):
    return {"title": title, "url": url or f"https://x.vn/{source}/{at:%d%H%M}", "source": source, "published": at.isoformat(), "kinds": list(kinds)}


def down(url):
    raise OSError("down")


def test_only_sorted_headlines_are_kept_once_each_for_ninety_days(tmp_path):
    old, at = item("BBC", NOW - timedelta(days=91)), NOW - timedelta(hours=1)
    keep_headlines(tmp_path, [old, item("BBC", at), item("NPR", at, kinds=())], [], now=NOW - timedelta(days=2))
    keep_headlines(tmp_path, [item("BBC", at, title="Tiêu đề sửa lại")], ["NPR"], now=NOW)
    out = war_view(tmp_path, get=down, now=NOW)
    assert [h["title"] for h in out["headlines"]] == ["Mỹ tấn công Iran"]
    assert out["read_at"] == NOW.isoformat() and out["unread"] == ["NPR"] and out["late"] is False
    assert war_view(tmp_path, get=down, now=NOW + timedelta(minutes=31))["late"] is True


def test_each_kind_says_how_many_papers_carried_it_within_six_hours(tmp_path):
    a = NOW - timedelta(hours=8)
    keep_headlines(tmp_path, [item("BBC", a), item("NPR", a + timedelta(hours=5)), item("NPR", a + timedelta(hours=5, minutes=5)),
                              item("Tuổi Trẻ", NOW, kinds=("shipping",))], [], now=NOW)
    rows = war_view(tmp_path, get=down, now=NOW)["headlines"]
    assert [(r["source"], r["kinds"]) for r in rows] == [
        ("Tuổi Trẻ", [{"label": "Hormuz và tàu dầu", "papers": 1}]), ("NPR", [{"label": "Iran bị tấn công", "papers": 2}]),
        ("NPR", [{"label": "Iran bị tấn công", "papers": 2}]), ("BBC", [{"label": "Iran bị tấn công", "papers": 2}])]


def test_prices_are_set_against_the_last_figure_before_the_first_of_january(tmp_path):
    store = MacroStore(tmp_path)
    store.upsert("brent", [(date(2026, 12, 30), "80"), (date(2026, 12, 31), "90")], entry="auto")
    store.upsert("wti", [(date(2026, 12, 31), "80"), (date(2027, 1, 1), "84")], entry="auto")
    store.upsert("dxy", [(date(2026, 12, 20), "100"), (date(2027, 1, 1), "101")], entry="auto")
    rows = {r["id"]: r for r in war_view(tmp_path, get=down, now=NOW)["prices"]}
    assert (rows["wti"]["before"], rows["wti"]["value"], rows["wti"]["change_pct"]) == ({"date": "2026-12-31", "value": "80"}, "84", "0.0500")
    assert rows["brent"]["change_pct"] is None and rows["brent"]["reason"] == "Chưa có số mới sau 31/12/2026" and rows["brent"]["value"] == "90"
    assert rows["dxy"]["change_pct"] is None and rows["dxy"]["reason"] == "Thiếu số cuối năm 2026 để so"
    assert rows["usd_vnd"]["value"] is None and rows["usd_vnd"]["reason"] == "Chưa có số trong kho"


def test_gold_and_bitcoin_are_live_and_fall_back_to_the_stored_day(tmp_path):
    folder = tmp_path / "trend-sources"
    folder.mkdir()
    for key in ("GOLD-1d", "BTC-1d"):
        (folder / f"{key}.json").write_text(json.dumps({"points": [["2026-12-31", "1000"], ["2027-01-01", "1100"]]}), encoding="utf-8")
    assert SeriesStore(folder).points("GOLD-1d"), "the store's file format changed"

    def get(url):
        if "PAXG" in url:
            return json.dumps({"last": "1200", "open": "1"})
        raise OSError("down")
    rows = {r["id"]: r for r in war_view(tmp_path, get=get, now=NOW)["prices"]}
    assert rows["gold"]["change_pct"] == "0.2000" and rows["gold"]["live"] is True and rows["gold"]["at"] == NOW.isoformat()
    assert rows["bitcoin"]["change_pct"] == "0.1000" and rows["bitcoin"]["live"] is False and rows["bitcoin"]["at"] == "2027-01-01"


def test_nothing_read_yet_says_so(tmp_path):
    out = war_view(tmp_path, get=down, now=NOW)
    assert out["read_at"] is None and out["headlines"] == [] and len(out["prices"]) == 6
