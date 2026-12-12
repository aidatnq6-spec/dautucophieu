"""Thuyết minh tự động từ Vietcap (spec 2026-11-25-thuyet-minh-tu-dong-design.md): the notes of non-financial companies, 10 s apart, weekly."""

import json
from datetime import datetime, timedelta, timezone

from investment_agent.market.company_notes import FIELDS_VERSION, CompanyNoteStore, parse_company_notes, sync_company_notes

B = 10**9
NOW = datetime(2026, 11, 25, 13, tzinfo=timezone.utc)


def body(symbol="HPG", **more):
    """HPG 2021 as Vietcap gives it: amounts in đồng, floats."""
    year = {"ticker": symbol, "yearReport": 2021, "lengthReport": 5, "noc66": 37547.0 * B, "noc67": 6200.6 * B, "noc94": 13464.9 * B, "noc96": 0.0,
            "noc123": 1194.4 * B, "noc155": 504.2 * B, "noc128": 46.6 * B, "noc132": 2525.8 * B, "noc36": 82616.6 * B, "noc37": 9767.3 * B, "noc38": -1357.8 * B,
            "noc999": 1.0, "noc125": None, **more}
    quarter = {"ticker": symbol, "yearReport": 2026, "lengthReport": 3, "noc66": 1.0 * B}
    return json.dumps({"data": {"years": [year], "quarters": [quarter]}})


def test_the_notes_kept_are_named_in_whole_dong_and_missing_figures_are_left_out():
    out = parse_company_notes(body(), symbol="HPG")
    y = out["years"]["2021"]
    assert y["st_loans_contract"] == str(37547 * B) and y["lt_due"] == "6200600000000" and y["lt_bank"] == "13464900000000" and y["bonds"] == "0"
    assert y["fin_interest"] == "1194400000000" and y["fin_disposals"] == "504200000000" and y["fin_fx_unrealised"] == "46600000000"
    assert y["exp_interest"] == "2525800000000" and y["ppe_cost_open"] == "82616600000000" and y["ppe_cost_add"] == "9767300000000"
    assert y["ppe_cost_out"] == "-1357800000000"
    assert "fin_dividends" not in y  # None from the source: not a zero
    assert not any(k.startswith("noc") for k in y)  # only the named lines
    assert out["quarters"] == {"2026-Q3": {"st_loans_contract": str(B)}}
    assert parse_company_notes(body(symbol="FPT"), symbol="HPG")["years"] == {}  # another ticker's rows


def test_the_sync_waits_ten_seconds_before_every_call_takes_the_oldest_fifteen_and_stops_when_refused(tmp_path):
    store = CompanyNoteStore(tmp_path)
    for s in ("AAA", "BBB"):
        store.save({"symbol": s, "fetched_at": (NOW - timedelta(days=2)).isoformat(), "source": "vietcap:iq", "fields_version": FIELDS_VERSION, "years": {}, "quarters": {}})
    sleeps, calls = [], []

    def get(url):
        calls.append(url)
        if "CCC" in url:
            raise RuntimeError("418")
        return body(symbol=url.split("/company/")[1].split("/")[0])
    sectors = {"AAA": "Công nghệ", "BBB": "Bán lẻ", "CCC": "Thép", "DDD": "Thép", "VCB": "Ngân hàng"}
    results = sync_company_notes(store, sectors, get=get, sleep=sleeps.append, now=NOW)
    assert results == {"AAA": "fresh", "BBB": "fresh", "CCC": "error:RuntimeError", "DDD": "skipped"}  # banks are not asked
    assert sleeps == [10] and len(calls) == 1  # waits even before the first call (Vietcap was just called by bank-notes-sync)
    later = sync_company_notes(store, {"DDD": "Thép"}, get=get, sleep=sleeps.append, now=NOW)
    assert later == {"DDD": "ok"} and store.read("DDD")["years"]["2021"]["lt_due"] == "6200600000000"
    many = {f"T{i:02d}": "Thép" for i in range(50)}
    done = sync_company_notes(CompanyNoteStore(tmp_path / "m"), many, get=get, sleep=lambda s: None, now=NOW)
    assert sum(1 for v in done.values() if v == "ok") == 40 and sum(1 for v in done.values() if v == "later") == 10  # at most 40 a run (owner, 26/11/2026)


def test_costs_by_element_and_inventory_by_kind_are_kept_and_an_older_set_of_lines_is_read_again_owner_25_11_2026(tmp_path):
    """Chi phí theo yếu tố (noc140–145) and hàng tồn kho theo loại (noc15–24); a record kept with fewer lines is due before its week is out."""
    from investment_agent.market.company_notes import FIELDS_VERSION
    out = parse_company_notes(body(noc140=100.0 * B, noc141=60.0 * B, noc142=15.0 * B, noc143=10.0 * B, noc144=10.0 * B, noc145=5.0 * B,
                                   noc17=30.0 * B, noc20=20.0 * B, noc24=7.0 * B), symbol="HPG")["years"]["2021"]
    assert (out["cost_total"], out["cost_materials"], out["cost_labour"], out["cost_depreciation"], out["cost_services"], out["cost_other"]) == tuple(
        str(v * B) for v in (100, 60, 15, 10, 10, 5))
    assert (out["inv_materials"], out["inv_finished"], out["inv_property"]) == (str(30 * B), str(20 * B), str(7 * B))
    store = CompanyNoteStore(tmp_path)
    store.save({"symbol": "HPG", "fetched_at": (NOW - timedelta(days=1)).isoformat(), "source": "vietcap:iq", "years": {}, "quarters": {}})  # no version: the first set
    got = sync_company_notes(store, {"HPG": "Thép"}, get=lambda url: body(), sleep=lambda s: None, now=NOW)
    assert got == {"HPG": "ok"} and store.read("HPG")["fields_version"] == FIELDS_VERSION >= 2
    assert sync_company_notes(store, {"HPG": "Thép"}, get=lambda url: body(), sleep=lambda s: None, now=NOW) == {"HPG": "fresh"}


def test_every_other_non_financial_hose_company_follows_the_watched_ones_and_waits_two_weeks(tmp_path):
    # Thuyết minh toàn HOSE (owner, 26/11/2026): watched companies first and weekly; the rest after them, every 14 days
    store = CompanyNoteStore(tmp_path)
    store.save({"symbol": "OLD", "fetched_at": (NOW - timedelta(days=10)).isoformat(), "source": "vietcap:iq", "fields_version": FIELDS_VERSION, "years": {}, "quarters": {}})
    store.save({"symbol": "STL", "fetched_at": (NOW - timedelta(days=15)).isoformat(), "source": "vietcap:iq", "fields_version": FIELDS_VERSION, "years": {}, "quarters": {}})
    calls = []

    def get(url):
        symbol = url.split("/company/")[1].split("/")[0]
        calls.append(symbol)
        return body(symbol=symbol)
    results = sync_company_notes(store, {"WAT": "Thép"}, others={"OLD": "Thép", "STL": "Thép", "NEW": "Bán lẻ", "BNK": "Ngân hàng"},
                                 get=get, sleep=lambda s: None, now=NOW, limit=2)
    assert calls == ["WAT", "NEW"]  # the watched one first; then the never-asked one; banks are never asked
    assert results == {"WAT": "ok", "NEW": "ok", "OLD": "fresh", "STL": "later"}  # 10 days is fresh for the others, 15 is not


def test_a_company_the_source_has_no_notes_for_is_missing_not_failed_and_is_asked_again_when_its_turn_comes(tmp_path):
    # Vietcap answers with no rows for a company (a new listing): kept as missing with when it was asked, not an error every night
    store = CompanyNoteStore(tmp_path)
    empty = json.dumps({"data": {"years": [], "quarters": []}})
    calls = []

    def get(url):
        symbol = url.split("/company/")[1].split("/")[0]
        calls.append(symbol)
        return empty if symbol == "NOO" else body(symbol=symbol)
    results = sync_company_notes(store, {"NOO": "Bất động sản", "HPG": "Thép"}, get=get, sleep=lambda s: None, now=NOW)
    assert results == {"HPG": "ok", "NOO": "missing"}
    assert store.read("NOO") is None  # nothing is made up for the company's own file
    assert store.read_absent() == {"NOO": NOW.isoformat()}
    calls.clear()
    again = sync_company_notes(store, {"NOO": "Bất động sản"}, get=get, sleep=lambda s: None, now=NOW + timedelta(days=6))
    assert again == {"NOO": "missing"} and calls == []  # waits its week like a kept company
    week = sync_company_notes(store, {"NOO": "Bất động sản"}, get=lambda url: body(symbol="NOO"), sleep=lambda s: None, now=NOW + timedelta(days=8))
    assert week == {"NOO": "ok"} and store.read("NOO")["years"] and store.read_absent() == {}  # notes appeared: no longer missing


def test_cash_by_kind_is_kept_and_shown_as_its_own_group_owner_12_12_2026():
    """Tiền mặt tại quỹ (Behind the Numbers, buổi 1: JVC's 465 tỷ in its safe): Vietcap's noc1 Tiền và tương đương tiền, noc2 Tiền mặt, noc3 Tiền
    gửi ngân hàng, noc4 Tiền đang chuyển, noc5 Các khoản tương đương tiền (names checked in financial-statement/metrics on 12/12/2026)."""
    from investment_agent.market.company_notes import NOTE_GROUPS, NOTE_LABELS
    out = parse_company_notes(body(noc1=133.3 * B, noc2=8.1 * B, noc3=19.3 * B, noc4=0.0, noc5=105.9 * B), symbol="HPG")["years"]["2021"]
    assert (out["cash_total"], out["cash_on_hand"], out["cash_bank"], out["cash_transit"], out["cash_equivalents"]) == (
        "133300000000", "8100000000", "19300000000", "0", "105900000000")
    assert NOTE_GROUPS["tien"] == ("cash_on_hand", "cash_bank", "cash_transit", "cash_equivalents", "cash_total")
    assert NOTE_LABELS["cash_on_hand"] == "Tiền mặt tại quỹ" and FIELDS_VERSION >= 3
