"""Mùa báo cáo in Telegram (02/01/2027): the page's own view, one line a fact. Synthetic tickers and figures."""

import pytest

from investment_agent.services.assistant_answers import answer
from investment_agent.services.assistant_words import Intent, parse


def row(symbol, **over):
    return {"symbol": symbol, "held": False, "reported": True, "npat": "2500000000000", "yoy": "0.2", "qoq": "-0.031", "ytd": "1", "ytd_yoy": "0.15", "plan_ratio": "0.82",
            "plan_label": "LNTT", "vs_forecast": "-0.05", "seasonal_share": "0.25", "review": None, "posted": "2027-01-20", "labels": None, "broken": [], **over}


def late(symbol, **over):
    return row(symbol, reported=False, npat=None, yoy=None, qoq=None, ytd=None, ytd_yoy=None, plan_ratio=None, vs_forecast=None, seasonal_share=None, posted=None, **over)


def view(rows, **over):
    return {"quarter": "2026-Q4", "label": "Q4/2026", "label_ago": "Q4/2025", "rows": rows, "watched": len(rows), "reported": sum(r["reported"] for r in rows), "fresh": [],
            "waiting": [], "with_labels": True, "review_order": [], "cash": [], "verdicts": {"keep": "Giữ luận điểm"}, **over}


WATCH = {"rows": [{"ticker": s, "close": "95000", "date": "2026-12-31", "change_1d": "0.01", "change_20d": "0.02", "held": False} for s in ("AAA", "BBB")]}


def ask(intent, page):
    a = answer(intent, lambda path, body=None: {"earnings": page, "watchlist": WATCH}.get(path))
    return a, "\n".join([a.title, *a.lines])


def test_how_far_the_season_is_what_is_new_and_what_is_missing():
    rows = [row("AAA"), row("BBB", yoy="-0.1"), row("CCC", yoy=None, held=True, broken=["Biên gộp"]), row("DDD", held=True, review="keep"), late("EEE"), late("FFF")]
    a, out = ask(Intent("season"), view(rows, fresh=["BBB", "AAA"], review_order=["CCC", "DDD"],
                 waiting=[{"symbol": "EEE", "held": False, "posted_ago": "2026-01-30", "overdue": True}, {"symbol": "FFF", "held": False, "posted_ago": None, "overdue": False}],
                 cash=[{"symbol": "AAA", "kind": "paper_profit"}, {"symbol": "BBB", "kind": "cash_above"}, {"symbol": "CCC", "kind": None}]))
    assert a.title == "Mùa báo cáo Q4/2026"
    assert "4/6 mã theo dõi đã có báo cáo; mới trong 3 ngày: 2 mã." in out
    assert "So cùng kỳ: 2 mã tăng, 1 mã giảm, 1 mã chưa so được." in out
    assert "• BBB: lãi 2.500 tỷ, so cùng kỳ −10,0%." in out
    assert "Chưa có (2): EEE (30/01/2026, đã quá ngày này), FFF (không có ngày)." in out and "VNDirect đưa số Q4/2025 lên" in out
    assert "Đang nắm, chưa rà luận điểm: CCC (có điều kiện bị phá)." in out
    assert "Lãi chưa thành tiền: AAA." in out and "Tiền vượt xa lợi nhuận: BBB." in out
    assert a.buttons[0] == [("BBB", "s:BBB:season"), ("AAA", "s:AAA:season"), ("CCC", "s:CCC:season")]


def test_a_finished_season_and_one_with_nothing_yet():
    _, out = ask(Intent("season"), view([row("AAA")]))
    assert "Mọi mã theo dõi đã có báo cáo Q4/2026." in out and "Chưa có (" not in out and "chưa rà" not in out
    assert "Chưa có báo cáo quý nào" in ask(Intent("season"), {"quarter": None, "rows": [], "watched": 2, "reported": 0})[1]
    assert "Chưa đọc được" in ask(Intent("season"), None)[1]


def test_long_lists_are_cut_and_say_how_many_are_left():
    names = [f"A{i:02d}" for i in range(20)]
    _, out = ask(Intent("season"), view([late(n) for n in names[:15]] + [row(n) for n in names[15:]],
                                         waiting=[{"symbol": n, "held": False, "posted_ago": "2026-01-30", "overdue": False} for n in names[:15]]))
    assert "Chưa có (15):" in out and "A11" in out and "A12" not in out and "và 3 mã nữa" in out


def test_one_ticker_in_full():
    labels = {"on": [{"label": "Phải thu tăng nhanh"}], "off": [{"label": "Nợ vay cao"}], "reason": None}
    a, out = ask(Intent("stock", "AAA", "season"), view([row("AAA", held=True, labels=labels, broken=["Biên gộp"])], cash=[{"symbol": "AAA", "kind": "paper_profit"}]))
    assert "Q4/2026: lãi 2.500 tỷ (sau thuế, công ty mẹ), so cùng kỳ +20,0%, so quý trước −3,1%." in out
    assert "Lũy kế từ đầu năm so cùng kỳ +15,0%; đạt 82% kế hoạch năm (LNTT)." in out
    assert "Kém 5% so với dự phóng của bạn." in out and "Quý này thường chiếm 25% lợi nhuận cả năm." in out
    assert "Nhãn mới bật: Phải thu tăng nhanh. Nhãn đã tắt: Nợ vay cao." in out and "Điều kiện bị phá: Biên gộp." in out
    assert "Lãi chưa thành tiền: có lãi nhưng tiền kinh doanh âm." in out and "Chưa rà luận điểm sau báo cáo này." in out and "VNDirect đưa số lên ngày 20/01/2027." in out
    assert ("Báo cáo quý", "s:AAA:season") not in [b for r in a.buttons for b in r]


def test_a_loss_a_jump_and_missing_figures_are_written_as_they_are():
    _, out = ask(Intent("stock", "AAA", "season"), view([row("AAA", npat="-12500000000", yoy=None, qoq="14", ytd_yoy=None, plan_ratio=None, vs_forecast=None, seasonal_share=None, posted=None,
                                                              labels={"on": [], "off": [], "reason": "Chưa có số cả năm 2026"})]))
    assert "lỗ 12,5 tỷ (sau thuế, công ty mẹ), so cùng kỳ chưa so được, so quý trước gấp 15 lần." in out
    assert "Lũy kế từ đầu năm so cùng kỳ chưa so được; chưa có số kế hoạch năm." in out and "dự phóng" not in out and "thường chiếm" not in out
    assert "Chưa so được nhãn: Chưa có số cả năm 2026." in out and "rà luận điểm" not in out
    _, out = ask(Intent("stock", "AAA", "season"), view([row("AAA", npat=None)]))
    assert "chưa có số lợi nhuận" in out


def test_a_ticker_that_has_not_reported():
    page = view([late("BBB")], waiting=[{"symbol": "BBB", "held": False, "posted_ago": "2026-01-30", "overdue": False}])
    assert "Chưa có báo cáo Q4/2026. VNDirect đưa số Q4/2025 lên ngày 30/01/2026." in ask(Intent("stock", "BBB", "season"), page)[1]
    assert "Chưa có báo cáo quý nào" in ask(Intent("stock", "BBB", "season"), {"quarter": None, "rows": []})[1]
    assert "Chưa đọc được báo cáo quý" in ask(Intent("stock", "BBB", "season"), None)[1]


@pytest.mark.parametrize("text,kind,focus", [("mùa báo cáo", "season", None), ("kết quả kinh doanh", "season", None), ("BCTC", "season", None), ("lợi nhuận", "season", None), ("báo cáo AAA", "stock", "season"),
                                             ("kết quả kinh doanh AAA", "stock", "season"), ("lợi nhuận aaa", "stock", "season"), ("báo cáo phiên", "report", None)])
def test_the_words_that_lead_here(text, kind, focus):
    intent = parse(text, ["AAA"])
    assert (intent.kind, intent.focus) == (kind, focus)
