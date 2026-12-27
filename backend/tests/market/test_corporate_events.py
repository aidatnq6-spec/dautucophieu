from datetime import date

from investment_agent.market.corporate_events import EventStore, due_reminders, normalise, render_reminders

RAW = [
    {"id": 1, "symbol": "MBB", "event_code": "DIV", "event_title_vi": "Trả cổ tức bằng tiền mặt - Cả năm 2025 - 1,000 VND",
     "exright_date": "2026-11-03 00:00:00+07:00", "record_date": "2026-11-04 00:00:00+07:00", "payout_date": "2026-11-17 00:00:00+07:00",
     "display_date1": "2026-11-03 00:00:00+07:00", "exercise_ratio": 0.1, "value_per_share": 1000.0},
    {"id": 2, "symbol": "MBB", "event_code": "ISS", "event_title_vi": "Phát hành cổ phiếu - Trả Cổ tức bằng Cổ phiếu tỉ lệ 15.0%",
     "exright_date": "2026-11-20 00:00:00+07:00", "record_date": None, "payout_date": None, "display_date1": "2026-11-20 00:00:00+07:00",
     "exercise_ratio": 0.15, "value_per_share": None},
    {"id": 3, "symbol": "MBB", "event_code": "AGME", "event_title_vi": "MBB - Tổ chức ĐHĐCĐ bất thường 2026",
     "exright_date": "2026-10-01 00:00:00+07:00", "record_date": "2026-10-02 00:00:00+07:00", "payout_date": None,
     "display_date1": "2026-10-30 00:00:00+07:00", "exercise_ratio": None, "value_per_share": None},
    {"id": 4, "symbol": "MBB", "event_code": "DDIND", "event_title_vi": "Nguyễn Văn A - Đăng kí Mua 100 MBB",
     "exright_date": None, "record_date": None, "payout_date": None, "display_date1": "2026-10-28 00:00:00+07:00",
     "exercise_ratio": None, "value_per_share": None},
    {"id": 5, "symbol": "MBB", "event_code": "DIV", "event_title_vi": "Trả cổ tức - chưa có ngày", "exright_date": None,
     "record_date": None, "payout_date": None, "display_date1": None, "exercise_ratio": None, "value_per_share": 500.0},
]


def test_events_are_normalised_with_the_date_that_matters():
    out = {e["id"]: e for e in normalise(RAW)}
    assert out["MBB-1"]["kind"] == "dividend_cash" and out["MBB-1"]["key_date"] == "2026-11-03" and out["MBB-1"]["payout"] == "2026-11-17"
    assert out["MBB-2"]["kind"] == "issue" and out["MBB-2"]["key_date"] == "2026-11-20"
    assert out["MBB-3"]["kind"] == "meeting" and out["MBB-3"]["key_date"] == "2026-10-30"  # the meeting day, not the record date
    assert out["MBB-4"]["kind"] == "insider"
    assert out["MBB-5"]["key_date"] is None


def test_reminders_cover_the_next_five_days_once_and_skip_insiders_and_undated(tmp_path):
    store = EventStore(tmp_path)
    store.save("MBB", normalise(RAW), fetched_at="2026-10-26T15:40:00+07:00")
    due = due_reminders(store, symbols=["MBB"], today=date(2026, 10, 29), days=5)
    assert [e["id"] for e in due] == ["MBB-3", "MBB-1"]  # meeting 30/10, dividend ex-date 03/11; issue 20/11 is too far
    store.mark_notified([e["id"] for e in due])
    assert due_reminders(store, symbols=["MBB"], today=date(2026, 10, 29), days=5) == []


def test_reminder_text_names_dates_and_amounts_and_marks_held_tickers():
    events = [e for e in normalise(RAW) if e["id"] in ("MBB-1", "MBB-3")]
    text = render_reminders(events, held={"MBB"}, today=date(2026, 10, 29))
    assert "LỊCH SỰ KIỆN 5 NGÀY TỚI" in text
    assert "MBB (đang nắm)" in text and "GDKHQ 03/11/2026" in text and "1.000 đ/cp" in text and "trả 17/11/2026" in text
    assert "ĐHĐCĐ bất thường 2026" in text and "họp 30/10/2026" in text
    assert "không phải khuyến nghị" in text


def test_run_refreshes_stale_tickers_then_reminds_once(tmp_path):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from investment_agent.market.corporate_events import events_run
    (tmp_path / "market-symbols.txt").write_text("MBB\nFPT\n", encoding="utf-8")
    fetched, sent = [], []

    def fetch(symbol):
        fetched.append(symbol)
        if symbol == "FPT":
            raise OSError("rate limited")
        return RAW
    now = datetime(2026, 10, 29, 15, 40, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh"))
    out = events_run(tmp_path, fetch=fetch, notify=lambda due: sent.append([e["id"] for e in due]) or True, now=now, pace=0)
    assert out == {"status": "ok", "refreshed": 1, "errors": {"FPT": "OSError"}, "reminded": 2}
    assert sent == [["MBB-3", "MBB-1"]]
    again = events_run(tmp_path, fetch=fetch, notify=lambda due: sent.append(due) or True, now=now, pace=0)
    assert fetched.count("MBB") == 1 and again["reminded"] == 0 and len(sent) == 1  # fresh data kept, nothing reminded twice


def test_a_failed_send_is_retried_next_run(tmp_path):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from investment_agent.market.corporate_events import events_run
    (tmp_path / "market-symbols.txt").write_text("MBB\n", encoding="utf-8")
    now = datetime(2026, 10, 29, 15, 40, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh"))
    assert events_run(tmp_path, fetch=lambda s: RAW, notify=lambda due: False, now=now, pace=0)["reminded"] == 0
    assert events_run(tmp_path, fetch=lambda s: RAW, notify=lambda due: True, now=now, pace=0)["reminded"] == 2


def test_stored_english_twins_are_left_out_when_read(tmp_path):
    store = EventStore(tmp_path)
    store.save("KDH", [{"id": "KDH-1.VN", "kind": "issue"}, {"id": "KDH-1.EN_GB", "kind": "issue"}, {"id": "KDH-2", "kind": "meeting"}],
               fetched_at="2026-11-26T08:00:00+07:00")
    assert [e["id"] for e in store.read("KDH")["events"]] == ["KDH-1.VN", "KDH-2"]
    assert [e["id"] for e in store.events(["KDH"])] == ["KDH-1.VN", "KDH-2"]


def test_a_listing_is_named_as_the_day_its_shares_trade_owner_14_12_2026(tmp_path):
    """VNDirect's LISTED date is the day the added shares start trading, not the day the listing takes effect: KDH's ESOP 2025 shares,
    listed from 13/08/2025 and locked for a year, show on 24/07/2026 (HOSE notice 1445/TB-SGDHCM, read 14/12/2026)."""
    row = {"id": 1, "code": "KDH", "type": "LISTED", "typeDesc": "Listed", "effectiveDate": "2026-07-24", "note": "Số lượng 9,960,000 CP"}
    e = normalise([row])[0]
    assert e["kind"] == "listing" and e["key_date"] == "2026-07-24"
    assert e["title"] == "Niêm yết bổ sung, ngày được giao dịch - Số lượng 9,960,000 CP"
    # VNDirect's updateListed ("NY bổ sung") twin of the same listing has no date: it keeps the plain name
    twin = normalise([{**row, "id": 2, "type": "updateListed", "typeDesc": "NY bổ sung", "effectiveDate": None}])[0]
    assert twin["key_date"] is None and twin["title"] == "Niêm yết bổ sung - Số lượng 9,960,000 CP"
    store = EventStore(tmp_path)  # a file saved before the rename is read with the new name
    store.save("KDH", [{"id": "KDH-1.VN", "code": "LISTED", "kind": "listing", "title": "Niêm yết bổ sung - Số lượng 9,960,000 CP"},
                       {"id": "KDH-3.VN", "code": "updateListed", "kind": "listing", "title": "Niêm yết bổ sung - Số lượng 9,960,000 CP"},
                       {"id": "KDH-2.VN", "code": "X", "kind": "other", "title": "Niêm yết bổ sung - khác"}], fetched_at="2026-12-14T08:00:00+07:00")
    assert [e["title"] for e in store.read("KDH")["events"]] == ["Niêm yết bổ sung, ngày được giao dịch - Số lượng 9,960,000 CP",
                                                                 "Niêm yết bổ sung - Số lượng 9,960,000 CP", "Niêm yết bổ sung - khác"]


def _dropping(tmp_path, symbols, fail):
    """events_run over `symbols`; `fail(symbol, nth)` returns the exception of that ticker's nth call, or None for an answer."""
    from datetime import datetime

    from investment_agent.market.corporate_events import events_run
    (tmp_path / "market-symbols.txt").write_text("\n".join(symbols) + "\n", encoding="utf-8")
    asked, slept, sent = [], [], []

    def fetch(symbol):
        asked.append(symbol)
        if (exc := fail(symbol, asked.count(symbol))) is not None:
            raise exc
        return [{**row, "symbol": symbol} for row in RAW]

    out = events_run(tmp_path, fetch=fetch, notify=lambda due: sent.append({e["symbol"] for e in due}) or True,
                     now=datetime.fromisoformat("2026-10-29T15:40:00+07:00"), pace=0, sleep=slept.append)
    return out, asked, slept, sent


def test_a_ticker_whose_connection_dropped_is_asked_once_more_before_the_reminders(tmp_path):
    import httpx
    out, asked, slept, sent = _dropping(tmp_path, ["AAA", "BBB", "CCC"], lambda s, n: httpx.ConnectTimeout("slow") if s == "AAA" and n == 1 else None)
    assert asked == ["AAA", "BBB", "CCC", "AAA"] and slept == [10.0]
    assert out["errors"] == {} and out["refreshed"] == 3
    assert sent == [{"AAA", "BBB", "CCC"}]


def test_a_ticker_dropped_twice_stays_an_error_and_a_bad_answer_is_not_asked_again(tmp_path):
    import httpx
    out, asked, _, _ = _dropping(tmp_path, ["AAA", "BBB", "CCC"], lambda s, n: {"AAA": httpx.ConnectError("off"), "BBB": ValueError("bad")}.get(s))
    assert asked == ["AAA", "BBB", "CCC", "AAA"]
    assert out["errors"] == {"AAA": "ConnectError", "BBB": "ValueError"} and out["refreshed"] == 1


def test_when_the_source_is_down_for_many_tickers_none_is_asked_again(tmp_path):
    import httpx
    symbols = [f"A{i:02d}" for i in range(11)]
    out, asked, slept, _ = _dropping(tmp_path, symbols, lambda s, n: httpx.ConnectError("off"))
    assert asked == symbols and slept == [] and len(out["errors"]) == 11
