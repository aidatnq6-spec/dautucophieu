"""The bot's answers: the web assistant's figures; a page that could not be read is said to be unread, never "nothing to note"."""

import pytest

from investment_agent.services.assistant_answers import MENU, answer
from investment_agent.services.assistant_words import Intent

ROW = {"ticker": "FPT", "close": "95000", "date": "2026-12-31", "change_1d": "0.0125", "change_20d": "-0.034", "held": False}
GLANCE = {"session_date": "2026-12-31", "attention": {"items": [{"level": "high", "text": "Việc A"}, {"level": "low", "text": "Việc B"}]},
          "kpis": {"market_value": "1000000", "held_count": 2, "unrealized_gain": "-50000", "day_change": "10000", "day_change_ratio": "0.01",
                   "vnindex_change_ratio": "-0.002"}}
MODEL = {"facts": {"valuation": ["P/E 20,1."]}, "bands": {"rows": [{"name": "P/E", "low": "80000", "mid": "90000", "high": "100000"}]},
         "scenarios": {"expected": "110000", "upside": "0.1579"}, "lights": {"good": 3, "watch": 1, "bad": 0},
         "catalysts": [{"when": "Quý 1", "text": "Xong rồi", "done": True}, {"when": "Quý 2", "text": "Nhà máy mới", "done": False}],
         "auto_catalysts": [{"when": "15/01/2027", "text": "Trả cổ tức"}]}


def reader(**pages):
    return lambda path, body=None: pages.get(path.replace("-", "_").replace("/", "__"))


def text(intent, **pages):
    a = answer(intent, reader(**pages))
    return "\n".join([a.title, *a.lines])


@pytest.mark.parametrize("kind", ["today", "portfolio", "money_in", "theses", "report", "health"])
def test_an_unread_page_is_said_to_be_unread(kind):
    assert "Chưa đọc được" in text(Intent(kind))


def test_what_needs_attention_today():
    assert "● Việc A\n○ Việc B" in text(Intent("today"), glance=GLANCE)
    assert "Không có gì cần để ý ngay." in text(Intent("today"), glance={**GLANCE, "attention": {"items": []}})


def test_the_portfolio_today():
    days = {"days": [{"date": "2026-12-30", "status": "missing"}, {"date": "2026-12-31", "status": "ok", "tickers": [{"symbol": "FPT", "amount": "9000"}]}]}
    out = text(Intent("portfolio"), glance=GLANCE, performance_daily=days)
    assert "1.000.000 đ (2 mã), lãi/lỗ so với vốn −50.000 đ" in out
    assert "Phiên 31/12/2026: +10.000 đ (+1,00%); VN-Index −0,20%." in out and "FPT +9.000 đ" in out
    no_day = {**GLANCE, "kpis": {**GLANCE["kpis"], "day_change": None}}
    assert "Chưa có hai phiên đóng cửa để so." in text(Intent("portfolio"), glance=no_day)


def test_money_coming_in_says_which_half_could_not_be_read():
    book = {"liquidity": {"maturing_90d": "3000000"}, "calendar": {"overdue": ["a"], "due_soon": [], "months": [
        {"month": "2027-02", "count": 1, "principal": "3000000", "interest": "90000"}]}}
    events = {"upcoming": [{"symbol": "FPT", "kind": "dividend_cash", "title": "Cổ tức 1.000 đ", "key_date": "2027-01-10", "payout": "2027-01-20", "held": True},
                           {"symbol": "HPG", "kind": "dividend_cash", "title": "Cổ tức", "key_date": None, "payout": None, "held": False}]}
    out = text(Intent("money_in"), deposit_book=book, events=events)
    assert "3.000.000 đ; 1 sổ đã quá hạn" in out and "Tháng 02/2027: 1 sổ, gốc 3.000.000 đ, lãi 90.000 đ." in out
    assert "FPT: Cổ tức 1.000 đ, GDKHQ 10/01/2027, trả 20/01/2027." in out and "HPG" not in out
    assert "Chưa đọc được lịch cổ tức." in text(Intent("money_in"), deposit_book=book)
    assert "Chưa đọc được sổ tiết kiệm." in text(Intent("money_in"), events=events)


def test_theses_to_look_at_again():
    def t(symbol, status, overdue=False):
        return {"symbol": symbol, "conditions": [{"status": status, "view": {"state": "ok"}}], "progress": {"overdue": overdue, "reached": False}}
    out = text(Intent("theses"), theses={"theses": [t("FPT", "broken"), t("HPG", None, True)], "missing": ["VIC"]})
    assert "Có điều kiện bị phá: FPT." in out and "chưa đạt: HPG." in out and "chưa có luận điểm: VIC." in out
    assert "Không luận điểm nào bị phá điều kiện." in text(Intent("theses"), theses={"theses": [], "missing": []})


def test_the_last_brief_is_sent_whole():
    asked = []

    def read(path, body=None):
        asked.append((path, body))
        return {"reports": [{"report_id": "r2", "session_date": "2026-12-31"}, {"report_id": "r1"}]} if path == "reports" else {"parts": ["(1/2)\nPhần một", "(2/2)\nPhần hai"]}
    a = answer(Intent("report"), read)
    assert asked[1] == ("notifications/preview", {"report_id": "r2"}) and a.parts == ["(1/2)\nPhần một", "(2/2)\nPhần hai"]
    assert "Chưa có bản tin nào." in text(Intent("report"), reports={"reports": []})


def test_the_health_of_the_system():
    assert "Hệ thống ổn" in text(Intent("health"), system_health={"ok": True, "problems": [], "last_finish": "2027-01-02T20:22:00+07:00"})
    assert "Có 1 vấn đề\nOMO: quá 5 ngày." in text(Intent("health"), system_health={"ok": False, "problems": [{"label": "OMO", "detail": "quá 5 ngày"}], "last_finish": None})


def test_a_ticker_gives_its_price_and_three_buttons():
    a = answer(Intent("stock", "FPT", "price"), reader(watchlist={"rows": [ROW]}))
    assert a.title == "FPT" and a.lines == ["Giá 95.000 đ (31/12/2026): phiên +1,25%, 20 phiên −3,4%."]
    assert a.buttons == [[("Định giá", "s:FPT:valuation"), ("Sự kiện", "s:FPT:events"), ("Luận điểm", "s:FPT:thesis")]]
    bare = {**ROW, "close": None, "date": None, "change_1d": None, "change_20d": None}
    assert "Giá chưa có: phiên chưa có, 20 phiên chưa có." in text(Intent("stock", "FPT", "price"), watchlist={"rows": [bare]})
    assert "Chưa đọc được giá" in text(Intent("stock", "FPT", "price"))


@pytest.mark.parametrize("focus,want", [("valuation", ["P/E 20,1.", "P/E: 80.000 đ – 100.000 đ (giữa 90.000 đ)."]), ("thesis", ["Giá kỳ vọng 110.000 đ (+15,8%).", "Đèn: 3 tốt, 1 theo dõi, 0 xấu."]),
                                        ("events", ["Quý 2: Nhà máy mới.", "15/01/2027: Trả cổ tức."])])
def test_a_ticker_in_more_depth(focus, want):
    a = answer(Intent("stock", "FPT", focus), reader(watchlist={"rows": [ROW]}, stock__FPT__model=MODEL))
    assert a.lines[1:] == want
    assert "Chưa đọc được" in text(Intent("stock", "FPT", focus), watchlist={"rows": [ROW]})


def test_a_question_it_does_not_know_gets_the_menu():
    a = answer(Intent("unknown"), reader())
    assert "chưa hiểu" in a.title and a.buttons == MENU
    assert [d for row in MENU for _, d in row] == ["q:today", "q:portfolio", "q:money_in", "q:theses", "q:report", "q:health"]
