from datetime import date, datetime, timedelta, timezone

from investment_agent.services.weekly_brief import compose, week_of, weekly_brief_run

SAT = date(2026, 10, 31)


def _brief(day, close, net):
    return {"session_date": day, "indices": {"status": "ok", "rows": [{"id": "VNINDEX", "status": "ok", "close": close}]},
            "hose": {"status": "ok", "foreign": {"net_value_bn": net}}}


INPUTS = {
    "series": [{"date": "2026-10-23", "portfolio": "110.00", "vnindex": "105.00"}, {"date": "2026-10-30", "portfolio": "112.20", "vnindex": "103.95"}],
    "briefs": {"2026-10-23": _brief("2026-10-23", "1760.00", "100"), "2026-10-27": _brief("2026-10-27", "1750.00", "-200.5"),
               "2026-10-28": _brief("2026-10-28", "1745.00", "-150"), "2026-10-30": _brief("2026-10-30", "1741.62", "-633.42")},
    "index": [(date(2026, 10, 23), 1760.0), (date(2026, 10, 30), 1741.62)],
    "closes": {"HPG": [(date(2026, 10, 23), 21.5), (date(2026, 10, 30), 21.0)], "SSI": [(date(2026, 10, 30), 19.3)]},
    "insider": {"HPG": [{"date": "2026-10-29", "kind": "Đăng kí mua", "shares": 1000000, "title": "Thông báo giao dịch của người nội bộ A",
                         "url": "https://dstock.vndirect.com.vn/tin-tuc/tin-tu-so/1"},
                        {"date": "2026-10-01", "kind": "Mua", "shares": 5, "title": "cũ", "url": None}]},
    "events": [{"symbol": "HPG", "kind": "dividend_cash", "key_date": "2026-11-04", "title": "Trả cổ tức bằng tiền - 500 đ/cp", "exright": "2026-11-04",
                "record": "2026-11-05", "payout": None, "value_per_share": 500.0, "id": "e1"},
               {"symbol": "HPG", "kind": "insider", "key_date": "2026-11-02", "title": "Đặng Ngọc Khánh - Đăng kí Bán 100,000 HPG", "exright": None,
                "record": None, "payout": None, "value_per_share": None, "id": "e3"},
               {"symbol": "FPT", "kind": "meeting", "key_date": "2026-11-20", "title": "FPT - ĐHCĐ bất thường", "exright": None, "record": None,
                "payout": None, "value_per_share": None, "id": "e2"}],
    "alerts": [{"symbol": "HPG", "op": "below", "price": "21", "triggered_at": "2026-10-30T03:30:00+00:00", "triggered_price": "20.95"},
               {"symbol": "VNINDEX", "op": "above", "price": "1800", "triggered_at": None, "triggered_price": None}],
}


def test_the_week_runs_monday_to_friday_before_the_weekend():
    assert week_of(SAT) == (date(2026, 10, 26), date(2026, 10, 30))
    assert week_of(date(2026, 11, 1)) == (date(2026, 10, 26), date(2026, 10, 30))


def test_brief_puts_the_portfolio_against_vnindex_then_foreign_flows_insiders_next_week_and_alerts():
    text = compose(**INPUTS, held={"HPG", "SSI"}, watched={"HPG", "SSI", "FPT"}, today=SAT)
    assert text.startswith("BẢN TIN TUẦN 26/10–30/10/2026")
    assert "Danh mục: +2,00% · VN-Index: −1,04% (1.741,62 điểm, tuần trước 1.760,00)" in text
    assert "Khối ngoại HOSE: bán ròng 983,9 tỷ đồng (3 phiên có số; thiếu 26/10, 29/10)" in text
    assert "HPG −2,33%" in text and "SSI: chưa có giá tuần trước" in text
    assert "HPG · 29/10: Đăng ký mua 1.000.000 cp — Thông báo giao dịch của người nội bộ A" in text and "cũ" not in text
    assert "HPG (đang nắm): Trả cổ tức bằng tiền · GDKHQ 04/11/2026 · 500 đ/cp · chốt 05/11/2026" in text
    assert "FPT" not in text.split("LỊCH TUẦN TỚI")[1].split("CẢNH BÁO")[0]  # 20/11 is beyond next week
    assert "Đặng Ngọc Khánh" not in text  # dividends, issues and meetings only, as the event reminders
    assert "HPG ≤ 21,00: đã báo 30/10 ở 20,95" in text and "1 cảnh báo đang chờ" in text
    assert text.rstrip().endswith("Không phải khuyến nghị.")


def _broken(kind, params, on, price, hold=None):
    return {"id": kind, "kind": kind, "params": params, "status": "broken", "broken_on": on, "broken_price": price, "hold": hold}


def test_broken_theses_still_held_show_what_happened_since_the_first_report_and_missing_theses_are_named():
    theses = [{"symbol": "HPG", "closed_on": None, "conditions": [
                   _broken("loss_vs_cost", {"pct": "10"}, "2026-10-23", "21500"),
                   _broken("f_score", {"n": 3}, "2026-10-20", "22000", hold={"until": "2026-11-20", "reason": "Chờ"}),  # held on: not listed
                   {"id": "ok", "kind": "macd_weekly", "params": {}, "status": "ok", "broken_on": None, "broken_price": None, "hold": None}]},
              {"symbol": "FPT", "closed_on": "2026-10-01", "conditions": [_broken("loss_vs_cost", {"pct": "10"}, "2026-09-01", "90000")]}]
    text = compose(**INPUTS, held={"HPG", "SSI"}, watched={"HPG", "SSI"}, today=SAT, theses=theses, costs={"HPG": "25000"}, shares={"HPG": 1000})
    part = text.split("LUẬN ĐIỂM ĐẦU TƯ")[1].split("CẢNH BÁO GIÁ")[0]
    assert "- HPG · Lỗ so với giá vốn (10%): báo từ 23/10 ở 21,50; từ đó −2,33%; vị thế hiện tại −4.000.000 đ so với giá vốn" in part
    assert "F-Score" not in part and "FPT" not in part and "MACD" not in part
    assert "Chưa có luận điểm: SSI" in part


def test_missing_inputs_are_named_not_filled():
    text = compose(series=[], index=[], briefs={}, closes={}, insider={}, events=[], alerts=[], held=set(), watched=set(), today=SAT)
    assert "Danh mục: chưa đủ dữ liệu hiệu quả cho tuần này" in text
    assert "VN-Index: chưa có số phiên cuối tuần" in text
    assert "Khối ngoại HOSE: chưa có số" in text
    assert "Không có thông báo mới của mã đang nắm." in text and "Không có sự kiện đã biết." in text


def test_sent_once_a_week_on_the_weekend(tmp_path):
    texts = []
    compose_inputs = lambda: INPUTS | {"held": {"HPG"}, "watched": {"HPG"}}  # noqa: E731
    friday = datetime(2026, 10, 30, 13, tzinfo=timezone.utc)
    assert weekly_brief_run(tmp_path, inputs=compose_inputs, send=lambda t: texts.append(t) or True, now=friday)["status"] == "skipped"
    saturday = datetime(2026, 10, 31, 1, 30, tzinfo=timezone.utc)
    assert weekly_brief_run(tmp_path, inputs=compose_inputs, send=lambda t: False, now=saturday)["sent"] is False
    assert weekly_brief_run(tmp_path, inputs=compose_inputs, send=lambda t: texts.append(t) or True, now=saturday)["sent"] is True
    sunday = datetime(2026, 11, 1, 1, 30, tzinfo=timezone.utc)
    assert weekly_brief_run(tmp_path, inputs=compose_inputs, send=lambda t: texts.append(t) or True, now=sunday)["status"] == "already_sent"
    assert len(texts) == 1


def test_inputs_are_gathered_from_stored_data_without_touching_the_network(tmp_path):
    import json as _json

    from investment_agent.cli import weekly_inputs
    from investment_agent.market.series import SeriesStore
    (tmp_path / "market-symbols.txt").write_text("HPG\nFPT\n", encoding="utf-8")
    (tmp_path / "brief").mkdir()
    (tmp_path / "brief" / "2026-10-30.json").write_text(_json.dumps(_brief("2026-10-30", "1741.62", "-633.42")), encoding="utf-8")
    SeriesStore(tmp_path / "trend-sources").upsert("HPG-1d", [(datetime(2026, 10, 30), "21")])
    got = weekly_inputs(tmp_path, ledger_events=[], held={"HPG"}, alerts=[], insider=lambda s: [], today=SAT)
    assert set(got["briefs"]) == {"2026-10-30"} and got["closes"]["HPG"] == [(date(2026, 10, 30), 21.0)] and got["index"] == []
    assert got["watched"] == {"HPG", "FPT"} and got["series"] == [] and got["insider"] == {"HPG": []}


def test_the_note_ends_with_what_needs_looking_at_and_says_nothing_when_there_is_none():
    text = compose(series=[], index=[], briefs={}, closes={}, insider={}, events=[], alerts=[], held=set(), watched=set(), today=SAT, todo=["KDH: đang -50,0% so với giá vốn"])
    assert "VIỆC CẦN XEM\n- KDH: đang -50,0% so với giá vốn" in text
    assert "VIỆC CẦN XEM" not in compose(series=[], index=[], briefs={}, closes={}, insider={}, events=[], alerts=[], held=set(), watched=set(), today=SAT, todo=[])



TITLES = {"paper_income": "Thu nhập tài chính chưa thu tiền", "other_receivables": "Phải thu khác lớn"}


def test_the_week_s_new_receivable_signs_macro_figures_and_failing_sources_are_listed():
    text = compose(**INPUTS, held={"HPG"}, watched={"HPG", "VCG"}, today=SAT,
                   signs={"before": {"VCG": ["other_receivables"], "HPG": ["paper_income"]}, "now": {"VCG": ["other_receivables", "paper_income"], "HPG": []},
                          "titles": TITLES},
                   macro={"before": {"vn_pmi": "2026-09-30"}, "now": {"vn_pmi": {"date": "2026-10-31", "value": "52.3", "label": "PMI sản xuất Việt Nam",
                                                                                   "unit": "điểm"},
                                                                        "wti": {"date": "2026-10-30", "value": "61.2", "label": "Giá dầu WTI", "unit": "USD/thùng"}}},
                   sources=[{"source": "Cục Thống kê (nso.gov.vn)", "labels": ["Bán lẻ", "FDI"], "fails": 5}])
    assert "DẤU HIỆU PHẢI THU TRONG TUẦN\n- Bật: VCG — Thu nhập tài chính chưa thu tiền\n- Tắt: HPG (đang nắm) — Thu nhập tài chính chưa thu tiền" in text
    assert "SỐ VĨ MÔ MỚI\n- PMI sản xuất Việt Nam: 52,3 điểm (kỳ 31/10/2026)" in text and "Giá dầu WTI" not in text  # a daily series is not news
    assert "NGUỒN SỐ LIỆU\n- Cục Thống kê (nso.gov.vn) lỗi 5 lượt liên tiếp: Bán lẻ, FDI" in text


def test_the_first_week_has_no_mark_to_compare_and_says_so():
    text = compose(**INPUTS, held=set(), watched={"VCG"}, today=SAT, signs={"before": None, "now": {"VCG": ["paper_income"]}, "titles": TITLES},
                   macro={"before": None, "now": {}}, sources=[])
    assert "DẤU HIỆU PHẢI THU TRONG TUẦN\nTuần đầu: phần mềm ghi mốc hôm nay, từ tuần sau sẽ báo dấu hiệu bật hoặc tắt." in text
    assert "NGUỒN SỐ LIỆU\nMọi nguồn đều lấy được ở lượt gần nhất." in text


def test_the_marks_are_kept_once_the_note_is_sent(tmp_path):
    import json
    got = lambda: INPUTS | {"held": set(), "watched": {"VCG"}, "signs": {"before": None, "now": {"VCG": ["paper_income"]}, "titles": TITLES},  # noqa: E731
                            "macro": {"before": None, "now": {"vn_pmi": {"date": "2026-10-31", "value": "52.3", "label": "PMI", "unit": "điểm"}}},
                            "sources": []}
    weekly_brief_run(tmp_path, inputs=got, send=lambda t: True, now=datetime(2026, 10, 31, 1, 30, tzinfo=timezone.utc))
    state = json.loads((tmp_path / "alerts" / "weekly.json").read_text(encoding="utf-8"))
    assert state["signs"] == {"VCG": ["paper_income"]} and state["macro"] == {"vn_pmi": "2026-10-31"}


def test_hand_entries_to_look_at_are_listed_or_the_note_says_there_are_none():
    issues = [{"indicator": "vn10y", "label": "Lợi suất TPCP 10 năm", "date": "2026-10-25", "value": "4.58", "reasons": ["ngày không có phiên giao dịch"]}]
    text = compose(**INPUTS, held=set(), watched=set(), today=SAT, manual=issues)
    assert "DỮ LIỆU NHẬP TAY CẦN XEM\n- Lợi suất TPCP 10 năm, 25/10/2026 = 4,58: ngày không có phiên giao dịch" in text
    assert "DỮ LIỆU NHẬP TAY CẦN XEM\nKhông có dòng nhập tay bất thường." in compose(**INPUTS, held=set(), watched=set(), today=SAT, manual=[])


def test_the_owners_catalysts_due_in_the_coming_week_and_those_already_due_are_listed():
    cats = [{"symbol": "PHP", "id": "c1", "when": "Q4/2026", "on": (SAT - timedelta(days=5)).isoformat(), "sign": "+", "text": "Bàn giao hạ tầng đợt 3",
             "source": "ĐHĐCĐ", "done": False, "auto": False, "due": True},
            {"symbol": "FPT", "id": "c2", "when": "", "on": (SAT + timedelta(days=3)).isoformat(), "sign": "-", "text": "Hết ưu đãi thuế", "source": "",
             "done": False, "auto": False, "due": False},
            {"symbol": "FPT", "id": "r", "when": "Q4/2026", "on": (SAT + timedelta(days=6)).isoformat(), "sign": "?",
             "text": "Hạn công bố báo cáo tài chính Q4/2026 (20 ngày sau khi hết quý)", "source": "", "done": False, "auto": True, "due": False}]
    text = compose(**INPUTS, held={"FPT"}, watched={"FPT", "PHP"}, today=SAT, catalysts=cats)
    d = lambda n: (SAT + timedelta(days=n)).strftime("%d/%m")  # noqa: E731
    assert (f"MỐC TRONG LUẬN ĐIỂM ({d(0)}–{d(7)})\n"
            f"- PHP · {d(-5)} (+): Bàn giao hạ tầng đợt 3 — đã đến mốc, chưa đánh dấu đã xảy ra\n"
            f"- FPT (đang nắm) · {d(3)} (−): Hết ưu đãi thuế\n"
            f"- FPT (đang nắm) · {d(6)}: Hạn công bố báo cáo tài chính Q4/2026 (20 ngày sau khi hết quý)") in text
    assert f"MỐC TRONG LUẬN ĐIỂM ({d(0)}–{d(7)})\nKhông có mốc nào trong 7 ngày tới." in compose(**INPUTS, held=set(), watched=set(), today=SAT, catalysts=[])
    assert "MỐC TRONG LUẬN ĐIỂM" not in compose(**INPUTS, held=set(), watched=set(), today=SAT)


def test_report_deadlines_of_the_same_day_are_one_line_with_the_held_tickers_named():
    on = (SAT + timedelta(days=4)).isoformat()
    cats = [{"symbol": s, "id": f"r{s}", "when": "Q4/2026", "on": on, "sign": "?", "text": "Hạn công bố báo cáo tài chính Q4/2026 (20 ngày sau khi hết quý)",
             "source": "Thông tư 96/2020 Điều 14", "done": False, "auto": True, "due": False} for s in ("PHP", "FPT", "HPG")]
    text = compose(**INPUTS, held={"FPT"}, watched={"FPT", "PHP", "HPG"}, today=SAT, catalysts=cats)
    d = (SAT + timedelta(days=4)).strftime("%d/%m")
    assert f"- {d}: Hạn công bố báo cáo tài chính Q4/2026 của 3 mã (20 ngày sau khi hết quý); đang nắm: FPT" in text
    assert text.count("Hạn công bố") == 1


def test_the_us_macro_events_of_the_coming_week_are_listed():
    events = [{"on": (SAT + timedelta(days=4)).isoformat(), "at": "02:00", "text": "Fed công bố quyết định lãi suất (họp 8–9/12)"},
              {"on": (SAT + timedelta(days=4)).isoformat(), "at": "20:30", "text": "Mỹ công bố CPI tháng 11/2026"}]
    d = (SAT + timedelta(days=4)).strftime("%d/%m")
    text = compose(**INPUTS, held=set(), watched=set(), today=SAT, us_events=events)
    assert (f"LỊCH VĨ MÔ MỸ ({SAT.strftime('%d/%m')}–{(SAT + timedelta(days=7)).strftime('%d/%m')}, giờ Việt Nam)\n"
            f"- {d} 02:00: Fed công bố quyết định lãi suất (họp 8–9/12)\n- {d} 20:30: Mỹ công bố CPI tháng 11/2026") in text
    assert "Không có lịch công bố nào" in compose(**INPUTS, held=set(), watched=set(), today=SAT, us_events=[])
    assert "LỊCH VĨ MÔ MỸ" not in compose(**INPUTS, held=set(), watched=set(), today=SAT)


def test_the_week_chain_is_one_sentence_and_the_sjc_gap_goes_to_the_gold_section():
    chain = {"mode": "tightening", "driver": "us_cpi", "nodes": [
        {"id": "us_cpi", "direction": "up"},
        {"id": "gold", "direction": "flat", "premium": {"world_per_chi": "12128663", "sjc_sell": "13750000", "gap": "1621337", "gap_pct": "0.1337"}}],
        "with": ["us_rates", "dxy", "usd_vnd"], "against": [], "flat": ["gold"], "missing": []}
    text = compose(**INPUTS, held=set(), watched=set(), today=SAT, us_chain=chain)
    assert ("CHUỖI LIÊN THỊ TRƯỜNG TRONG TUẦN\n"
            "- CPI Mỹ tăng nên chuỗi đang theo chiều thắt chặt. Khớp chuỗi: lãi suất Mỹ, DXY, tỷ giá USD/VND. Đi ngang: vàng.\n\n") in text
    assert ("VÀNG TRONG TUẦN\n- Vàng miếng SJC bán ra 13.750.000 đ/chỉ, cao hơn giá thế giới quy đổi 12.128.663 đ/chỉ là 1.621.337 đ "
            "(+13,4%)") in text  # without the week's prices, the section still carries the gap
    calm = {"mode": None, "driver": None, "nodes": [], "with": [], "against": [], "flat": [], "missing": []}
    assert "- Tuần này CPI Mỹ và lãi suất Mỹ đều đi ngang: chuỗi chưa có chiều rõ." in compose(**INPUTS, held=set(), watched=set(), today=SAT,
                                                                                          us_chain=calm)
    assert "CHUỖI LIÊN THỊ TRƯỜNG" not in compose(**INPUTS, held=set(), watched=set(), today=SAT)


def test_the_week_line_counts_the_session_signals():
    counts = {"sessions": 4, "green_over_red": 2, "red_over_green": 1, "low_liquidity": 2, "asia_sessions": 2, "asia_against": 1}
    text = compose(**INPUTS, held=set(), watched=set(), today=SAT, week_signals=counts)
    assert ("Tín hiệu trong tuần (4 phiên có số): 2 phiên xanh vỏ đỏ lòng, 1 phiên đỏ vỏ xanh lòng · 2 phiên thanh khoản thấp · "
            "1/2 phiên VN-Index ngược chiều châu Á") in text
    assert text.index("Tín hiệu trong tuần") < text.index("GIAO DỊCH NỘI BỘ")
    quiet = {"sessions": 5, "green_over_red": 0, "red_over_green": 0, "low_liquidity": 0, "asia_sessions": 0, "asia_against": 0}
    assert ("Tín hiệu trong tuần (5 phiên có số): 0 phiên xanh vỏ đỏ lòng · 0 phiên thanh khoản thấp · chưa có số châu Á cùng phiên"
            in compose(**INPUTS, held=set(), watched=set(), today=SAT, week_signals=quiet))
    assert "Tín hiệu trong tuần" not in compose(**INPUTS, held=set(), watched=set(), today=SAT)


def test_a_new_fuel_price_period_is_listed_with_its_change_from_the_one_before(tmp_path):
    from investment_agent.market.leading import MacroStore
    from investment_agent.services.weekly_brief import fuel_periods
    store = MacroStore(tmp_path)
    store.upsert("vn_ron95_price", [(date(2026, 10, 22), "25213"), (SAT - timedelta(days=3), "19840")], entry="manual")
    store.upsert("vn_diesel_price", [(date(2026, 10, 22), "29550")], entry="auto")
    specs = [{"id": "vn_ron95_price", "label": "Giá trần xăng E10 RON95-III (đồng/lít)"}, {"id": "vn_diesel_price", "label": "Giá trần dầu diesel 0,05S (đồng/lít)"}]
    rows = fuel_periods(tmp_path, specs, today=SAT)
    assert rows == [{"label": "Giá trần xăng E10 RON95-III", "date": (SAT - timedelta(days=3)).isoformat(), "value": "19840",
                     "previous": {"date": "2026-10-22", "value": "25213"}}]
    text = compose(**INPUTS, held=set(), watched=set(), today=SAT, fuel=rows)
    d = (SAT - timedelta(days=3)).strftime("%d/%m")
    assert f"GIÁ XĂNG DẦU (kỳ điều hành mới)\n- Giá trần xăng E10 RON95-III: 19.840 đ/lít từ {d} (−5.373 đ, −21,31% so với kỳ 22/10)" in text
    assert "GIÁ XĂNG DẦU" not in compose(**INPUTS, held=set(), watched=set(), today=SAT, fuel=[])


# --- Vàng trong tuần (owner's choice, 21/11/2026): world and SJC prices on the Friday against the Friday before; made-up figures ---

FRI, PREV_FRI = date(2026, 10, 30), date(2026, 10, 23)


def _gold_data(tmp_path, *, world, sjc, gap):
    import json

    from investment_agent.market.leading import MacroStore
    store = MacroStore(tmp_path)
    store.upsert("xau_usd", [(d, v) for d, v in world], entry="auto")
    store.upsert("sjc_gap_pct", [(d, v) for d, v in gap], entry="auto")
    (tmp_path / "gold-price-history.json").write_text(json.dumps({"Vàng miếng SJC": {d.isoformat(): v for d, v in sjc}}), encoding="utf-8")


def test_gold_week_takes_each_price_on_the_friday_and_the_friday_before(tmp_path):
    from investment_agent.services.weekly_brief import gold_week
    _gold_data(tmp_path, world=[(date(2026, 10, 21), "2400"), (date(2026, 10, 22), "2500"), (FRI - timedelta(days=1), "2550.5")],
               sjc=[(PREV_FRI, "14000000"), (FRI, "13860000"), (SAT, "13900000")], gap=[(PREV_FRI, "12.5")])
    g = gold_week(tmp_path, today=SAT)
    assert (g["end"], g["before"]) == ("2026-10-30", "2026-10-23")
    assert g["world"]["now"] == {"date": "2026-10-29", "value": "2550.5"}  # the last on or before Friday, within 3 days
    assert g["world"]["before"] == {"date": "2026-10-22", "value": "2500"}
    assert g["sjc"]["now"] == {"date": "2026-10-30", "value": "13860000"}  # Saturday's price belongs to next week
    assert g["gap_before"] == {"date": "2026-10-23", "value": "12.5"}


def test_gold_week_takes_no_figure_older_than_three_days(tmp_path):
    from investment_agent.services.weekly_brief import gold_week
    _gold_data(tmp_path, world=[(date(2026, 10, 26), "2500")], sjc=[(date(2026, 10, 19), "14000000"), (FRI, "13860000")], gap=[])
    g = gold_week(tmp_path, today=SAT)
    assert g["world"] == {"now": None, "before": None, "since": "2026-10-26", "latest": "2026-10-26"}
    assert g["sjc"]["before"] is None and g["sjc"]["since"] == "2026-10-19"
    assert g["gap_before"] is None


def test_the_gold_section_carries_both_prices_and_the_sjc_gap_moved_from_the_chain():
    premium = {"world_per_chi": "12128663", "sjc_sell": "13750000", "gap": "1621337", "gap_pct": "0.1337"}
    chain = {"mode": "tightening", "driver": "us_cpi", "nodes": [{"id": "us_cpi", "direction": "up"},
                                                                {"id": "gold", "direction": "flat", "premium": premium}],
             "with": ["us_rates", "dxy", "usd_vnd"], "against": [], "flat": ["gold"], "missing": []}
    gold = {"end": "2026-10-30", "before": "2026-10-23",
            "world": {"now": {"date": "2026-10-30", "value": "2550.5"}, "before": {"date": "2026-10-23", "value": "2500"},
                      "since": "2026-10-01", "latest": "2026-10-30"},
            "sjc": {"now": {"date": "2026-10-30", "value": "13860000"}, "before": {"date": "2026-10-23", "value": "14000000"},
                    "since": "2026-10-01", "latest": "2026-10-30"},
            "gap_before": {"date": "2026-10-23", "value": "12.5"}}
    text = compose(**INPUTS, held=set(), watched=set(), today=SAT, us_chain=chain, gold=gold)
    assert ("VÀNG TRONG TUẦN (23/10 → 30/10)\n"
            "- Vàng thế giới XAU/USD (gold-api.com): 2.550,50 USD/oz ngày 30/10 (+2,02% so với 2.500,00 ngày 23/10)\n"
            "- Vàng miếng SJC (Phú Quý mua vào): 13.860.000 đ/chỉ ngày 30/10 (−1,00% so với 14.000.000 ngày 23/10)\n"
            "- Vàng miếng SJC bán ra 13.750.000 đ/chỉ, cao hơn giá thế giới quy đổi 12.128.663 đ/chỉ là 1.621.337 đ (+13,4%); "
            "thứ Sáu trước (23/10): +12,5%") in text
    assert ("CHUỖI LIÊN THỊ TRƯỜNG TRONG TUẦN\n- CPI Mỹ tăng nên chuỗi đang theo chiều thắt chặt. Khớp chuỗi: lãi suất Mỹ, DXY, "
            "tỷ giá USD/VND. Đi ngang: vàng.\n\n") in text  # the gap line is no longer in the chain
    assert text.index("CHUỖI LIÊN THỊ TRƯỜNG") < text.index("VÀNG TRONG TUẦN")


def test_a_missing_gold_price_is_named_never_filled_in():
    gold = {"end": "2026-10-30", "before": "2026-10-23",
            "world": {"now": {"date": "2026-10-30", "value": "2550.5"}, "before": None, "since": "2026-10-26", "latest": "2026-10-30"},
            "sjc": {"now": None, "before": None, "since": "2026-10-01", "latest": "2026-10-20"}, "gap_before": None}
    text = compose(**INPUTS, held=set(), watched=set(), today=SAT, gold=gold)
    assert "- Vàng thế giới XAU/USD (gold-api.com): 2.550,50 USD/oz ngày 30/10; chưa có số thứ Sáu trước (lưu từ 26/10)" in text
    assert "- Vàng miếng SJC (Phú Quý mua vào): chưa có số trong tuần (số gần nhất 20/10)" in text
    empty = {**gold, "sjc": {"now": None, "before": None, "since": None, "latest": None}}
    assert "- Vàng miếng SJC (Phú Quý mua vào): chưa có số liệu" in compose(**INPUTS, held=set(), watched=set(), today=SAT, gold=empty)
    assert "VÀNG TRONG TUẦN" not in compose(**INPUTS, held=set(), watched=set(), today=SAT)


# Bản tin tuần on the web (owner, 21/11/2026): the text that went out is kept, one file a week, and can be sent again on request.
def test_the_text_that_went_out_is_kept_for_the_web_and_a_failed_send_keeps_nothing(tmp_path):
    from investment_agent.services.weekly_brief import read_weekly, weekly_list
    texts = []
    compose_inputs = lambda: INPUTS | {"held": set(), "watched": set()}  # noqa: E731
    saturday = datetime(2026, 10, 31, 1, 30, tzinfo=timezone.utc)
    weekly_brief_run(tmp_path, inputs=compose_inputs, send=lambda t: False, now=saturday)
    assert weekly_list(tmp_path) == []
    weekly_brief_run(tmp_path, inputs=compose_inputs, send=lambda t: texts.append(t) or True, now=saturday)
    assert weekly_list(tmp_path) == [{"week": "2026-10-30", "sent_at": saturday.isoformat()}]
    assert read_weekly(tmp_path, "2026-10-30")["text"] == texts[0] and read_weekly(tmp_path, "2026-10-23") is None
    assert read_weekly(tmp_path, "../alerts/weekly") is None  # a week is a date, never a path


def test_the_week_can_be_sent_again_on_request_and_the_kept_text_is_the_new_one(tmp_path):
    texts = []
    compose_inputs = lambda: INPUTS | {"held": set(), "watched": set()}  # noqa: E731
    saturday = datetime(2026, 10, 31, 1, 30, tzinfo=timezone.utc)
    weekly_brief_run(tmp_path, inputs=compose_inputs, send=lambda t: texts.append(t) or True, now=saturday)
    later = datetime(2026, 10, 31, 3, 0, tzinfo=timezone.utc)
    assert weekly_brief_run(tmp_path, inputs=compose_inputs, send=lambda t: texts.append(t) or True, now=later)["status"] == "already_sent"
    out = weekly_brief_run(tmp_path, inputs=compose_inputs, send=lambda t: texts.append(t) or True, now=later, resend=True)
    assert out == {"status": "ok", "week": "2026-10-30", "sent": True, "resent": True} and len(texts) == 2
    from investment_agent.services.weekly_brief import weekly_list
    assert weekly_list(tmp_path) == [{"week": "2026-10-30", "sent_at": later.isoformat()}]


def test_rights_sold_are_told_in_rights_not_shares():
    deals = {"SHB": [{"date": "2026-12-16", "kind": "Bán quyền mua", "shares": 93000, "title": "Báo cáo A"}, {"date": "2026-12-16", "kind": "Bán", "shares": 5000, "title": "Báo cáo B"},
                     {"date": "2026-12-16", "kind": "Thực hiện quyền mua", "shares": 700, "title": "Báo cáo C"}]}
    text = compose(series=[], index=[], briefs={}, closes={}, insider=deals, events=[], alerts=[], held={"SHB"}, watched=set(), today=date(2026, 12, 19))
    assert "Bán quyền mua 93.000 quyền — Báo cáo A" in text and "Bán 5.000 cp — Báo cáo B" in text
    assert "Thực hiện quyền mua 700 cp — Báo cáo C" in text
