"""Số vĩ mô mới (spec 2026-12-12): a monthly series' newest period, once it moves past the one last announced, is one line of the
Nhắc vĩ mô message; revisions of old periods, the owner's own entries and daily series are not announced."""

from datetime import date

from investment_agent.market.leading import MacroStore
from investment_agent.services.macro_alerts import macro_alerts_run
from investment_agent.services.new_figures import new_figures_note, tracked_series

TODAY = date(2026, 12, 12)


def note(tmp_path):
    return new_figures_note(tmp_path, today=TODAY)


def test_the_first_run_only_records_the_periods(tmp_path):
    MacroStore(tmp_path).upsert("vn_cpi_yoy", [(date(2026, 10, 31), "3.2")], entry="auto")
    text, commit = note(tmp_path)
    assert text is None
    assert commit(False)["first_run"] is True
    assert note(tmp_path)[0] is None


def test_a_new_month_is_one_line_with_the_month_before(tmp_path):
    store = MacroStore(tmp_path)
    store.upsert("vn_cpi_yoy", [(date(2026, 10, 31), "3.2")], entry="auto")
    note(tmp_path)[1](False)
    store.upsert("vn_cpi_yoy", [(date(2026, 11, 30), "3.45")], entry="auto")
    text, commit = note(tmp_path)
    assert text.startswith("SỐ VĨ MÔ MỚI")
    assert "Lạm phát Việt Nam (CPI, so cùng kỳ) tháng 11/2026: 3,45% (tháng 10/2026: 3,2%)" in text
    assert commit(True)["new"] == 1
    assert note(tmp_path)[0] is None  # announced once


def test_a_note_telegram_did_not_take_is_tried_again(tmp_path):
    store = MacroStore(tmp_path)
    store.upsert("vn_pmi", [(date(2026, 10, 31), "52.3")], entry="auto")
    note(tmp_path)[1](False)
    store.upsert("vn_pmi", [(date(2026, 11, 30), "52.1")], entry="auto")
    note(tmp_path)[1](False)
    assert "PMI sản xuất Việt Nam tháng 11/2026: 52,1 điểm" in note(tmp_path)[0]


def test_world_bank_series_are_announced_rounded_to_two_decimals(tmp_path):
    store = MacroStore(tmp_path)
    store.upsert("wb_vn_cpi_yoy", [(date(2026, 7, 31), "3.1234567")], entry="auto")
    note(tmp_path)[1](False)
    store.upsert("wb_vn_cpi_yoy", [(date(2026, 7, 31), "3.2"), (date(2026, 8, 31), "3.4567891")], entry="auto")
    text = note(tmp_path)[0]
    assert "World Bank: CPI Việt Nam so cùng kỳ (%) tháng 08/2026: 3,46 (tháng 07/2026: 3,2)" in text


def test_revisions_backfills_and_manual_entries_are_not_announced(tmp_path):
    store = MacroStore(tmp_path)
    store.upsert("vn_pmi", [(date(2026, 11, 30), "52.1")], entry="auto")
    store.upsert("us_pmi", [(date(2026, 10, 31), "48.7")], entry="manual")
    note(tmp_path)[1](False)
    store.upsert("vn_pmi", [(date(2026, 5, 31), "52.8"), (date(2026, 11, 30), "52.2")], entry="auto")  # a back month and a revision
    store.upsert("us_pmi", [(date(2026, 11, 30), "49.0")], entry="manual")  # the owner typed it in
    text, commit = note(tmp_path)
    assert text is None
    commit(False)
    store.upsert("us_pmi", [(date(2026, 12, 31), "49.5")], entry="auto")
    assert "PMI sản xuất Mỹ tháng 12/2026: 49,5 điểm (tháng 11/2026: 49 điểm)" in note(tmp_path)[0]


def test_a_series_seen_for_the_first_time_is_only_recorded(tmp_path):
    store = MacroStore(tmp_path)
    store.upsert("vn_cpi_yoy", [(date(2026, 10, 31), "3.2")], entry="auto")
    note(tmp_path)[1](False)
    store.upsert("vn_retail_yoy", [(date(2026, 11, 30), "9.1")], entry="auto")
    text, commit = note(tmp_path)
    assert text is None
    commit(False)
    store.upsert("vn_retail_yoy", [(date(2026, 12, 31), "9.4")], entry="auto")
    assert "tháng 12/2026: 9,4%" in note(tmp_path)[0]


def test_daily_and_retired_series_are_not_tracked():
    ids = tracked_series()
    assert {"vn_cpi_yoy", "vn_pmi", "us_cpi_yoy", "us_core_cpi_yoy", "m2_vn", "wb_vn_cpi_yoy", "wb_vn_iip", "wb_vn_usdvnd",
            "wb_vn_exports"} <= set(ids)
    assert not {"vn_interbank_on", "usd_vnd_vcb", "brent", "dxy", "foreign_net", "dollar_broad", "com_container_wci"} & set(ids)


def test_new_figures_ride_in_the_nhac_vi_mo_message(tmp_path):
    store = MacroStore(tmp_path)
    store.upsert("vn_cpi_yoy", [(date(2026, 10, 31), "3.2")], entry="auto")
    sent = []
    macro_alerts_run(tmp_path, send=lambda t: sent.append(t) or True, today=TODAY)
    store.upsert("vn_cpi_yoy", [(date(2026, 11, 30), "3.45")], entry="auto")
    out = macro_alerts_run(tmp_path, send=lambda t: sent.append(t) or True, today=TODAY)
    assert "new_figures" in out["parts"] and out["sent"] is True
    assert "SỐ VĨ MÔ MỚI" in sent[-1] and sent[-1].count("không phải khuyến nghị") == 1
    assert macro_alerts_run(tmp_path, send=lambda t: sent.append(t) or True, today=TODAY)["parts"] == []
