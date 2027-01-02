"""The bot's answers: the web assistant's figures; a page that could not be read is said to be unread, never "nothing to note"."""

import pytest

from investment_agent.services.assistant_answers import answer
from investment_agent.services.assistant_cards import MENU, PUBLIC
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


@pytest.mark.parametrize("kind", ["today", "portfolio", "money_in", "theses", "report", "health", "market", "macro", "gold", "war", "margin"])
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


def test_a_ticker_gives_its_price_and_four_buttons():
    a = answer(Intent("stock", "FPT", "price"), reader(watchlist={"rows": [ROW]}))
    assert a.title == "FPT" and a.lines == ["Giá 95.000 đ (31/12/2026): phiên +1,25%, 20 phiên −3,4%."]
    assert a.buttons == [[("Định giá", "s:FPT:valuation"), ("Sự kiện", "s:FPT:events")], [("Luận điểm", "s:FPT:thesis"), ("Báo cáo quý", "s:FPT:season")]]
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
    assert [d for row in MENU for _, d in row] == ["q:today", "q:portfolio", "q:money_in", "q:theses", "q:report", "q:season",
                                                   "q:market", "q:macro", "q:gold", "q:war", "q:health"]
    assert all(len(row) == 1 or max(len(label) for label, _ in row) <= 16 for row in MENU)  # a longer name is cut on a phone


# Bước 2 (02/01/2027): thị trường, vĩ mô, vàng, chiến sự. Public figures only, each with the day it belongs to.
INDEX = {"index": {"close": "1579.95", "date": "2026-12-31", "change_1d": "0.0035", "change_20d": "-0.0423", "ma20": "1625.31", "above_ma20": False}}
BREADTH = {"end": "2026-12-31", "above_ma50": {"above": 82, "counted": 410}, "moves": [{"sessions": 20, "index": -0.0423, "up": 106, "down": 292}]}


def series(**values):
    return {"rows": [{"id": k, "value": v[0], "date": v[1], "previous": v[2], "stale": False} for k, v in values.items()]}


def test_the_market():
    macro = series(vnindex_value=("12558.30", "2026-12-31", "10469.27"), foreign_net=("-315.46", "2026-12-30", "236.77"))
    out = text(Intent("market"), market__overview=INDEX, market__breadth=BREADTH, macro=macro, macro__asia={"line": "Châu Á: Nikkei 225 +0,50%"})
    assert "VN-Index 1.579,95 (31/12/2026): phiên +0,35%, 20 phiên −4,2%; dưới trung bình 20 phiên (1.625,31)." in out
    assert "82/410 mã trên trung bình 50 phiên; 20 phiên qua 106 mã tăng, 292 mã giảm (đến 31/12/2026)." in out
    assert "Giá trị giao dịch 12.558 tỷ đồng (31/12/2026), số trước 10.469 tỷ." in out
    assert "Khối ngoại bán ròng 315 tỷ đồng (30/12/2026)." in out and "Châu Á: Nikkei 225 +0,50%" in out
    alone = text(Intent("market"), market__overview=INDEX)
    assert "VN-Index 1.579,95" in alone and "Chưa đọc được độ rộng của sàn." in alone and "Chưa đọc được giá trị giao dịch, khối ngoại." in alone and "Chưa đọc được chỉ số châu Á." in alone
    assert "Chưa có số VN-Index." in text(Intent("market"), market__overview={"index": None}, macro=macro)
    assert "Chưa có số khối ngoại." in text(Intent("market"), market__overview=INDEX, macro=series())


def test_the_economy_reads_the_summary_as_it_stands():
    row = {"ten": "Đường lãi suất", "nhan": "đảo ngược", "canh_bao": True, "so": "TPCP 10 năm 4,46%", "ky": "30/12/2026", "ly_do": None, "cu": False}
    gone = {"ten": "Tài khóa", "nhan": None, "canh_bao": False, "so": None, "ky": None, "ly_do": "Chưa có số tháng 11", "cu": False}
    old = {**row, "ten": "Lạm phát", "nhan": "không rõ", "canh_bao": False, "ly_do": "CPI đổi ít", "cu": True}
    out = text(Intent("macro"), macro__summary={"dong": [row, gone, old]})
    assert "⚠ Đường lãi suất: đảo ngược. TPCP 10 năm 4,46% (30/12/2026)." in out
    assert "Tài khóa: chưa có. Chưa có số tháng 11." in out
    assert "Lạm phát: không rõ (CPI đổi ít). TPCP 10 năm 4,46% (30/12/2026, số đã cũ)." in out


def test_gold_says_the_unit_the_shop_and_the_time_of_each_price():
    def kind(name, buy, sell, at, moved):
        return {"kind": name, "shop": "x", "buy": buy, "sell": sell, "as_of": at, "before": moved and {"date": "2026-12-31", "buy": moved}}
    shops = {"rows": [kind("Vàng miếng SJC", "12950000", "13350000", "2027-01-01T08:51:00+07:00", "40000"),
                      kind("Vàng trang sức 98", "12397000", "12887000", "2027-01-01T08:51:00+07:00", None),
                      kind("Ngọc Thịnh: Vàng 9999 (nhẫn tròn)", "11600000", None, "2027-01-02T08:44:00+07:00", "0")]}
    world = {"prices": [{"id": "gold", "label": "Vàng thế giới", "unit": "USD/oz", "value": "3531.91", "at": "2027-01-02T21:52:55+07:00", "live": True,
                         "change_pct": "-0.0044", "reason": None}]}
    out = text(Intent("gold"), macro__gold_prices=shops, macro__war=world, macro=series(sjc_gap_pct=("18.13", "2027-01-02", "17.78")))
    assert "Giá trong nước, đồng/chỉ:" in out
    assert "Vàng miếng SJC: mua 12.950.000, bán 13.350.000 (08:51 01/01); giá mua +40.000 so với 31/12/2026." in out
    assert "Ngọc Thịnh: Vàng 9999 (nhẫn tròn): mua 11.600.000, bán chưa có (08:44 02/01); giá mua không đổi so với 31/12/2026." in out
    assert "trang sức" not in out  # the rows people ask for
    assert "Vàng thế giới 3.531,91 USD/oz (lúc 21:52 02/01)" in out and "Vàng miếng SJC cao hơn giá thế giới quy đổi 18,13% (02/01/2027)." in out
    alone = text(Intent("gold"), macro__war=world)
    assert "Chưa đọc được giá trong nước." in alone and "Chưa đọc được chênh lệch SJC." in alone
    assert "Chưa có giá trong nước." in text(Intent("gold"), macro__gold_prices={"rows": []})


def war(**over):
    head = {"title": "Tàu dầu bị chặn", "url": "https://example.vn/a", "source": "Tuổi Trẻ", "published": "2027-01-02T20:24:00+07:00", "kinds": [{"label": "Hormuz và tàu dầu", "papers": 1}]}
    price = {"id": "brent", "label": "Dầu Brent", "unit": "USD/thùng", "value": "90.33", "at": "2026-12-31", "live": False, "change_pct": None, "reason": "Chưa có số mới sau 31/12/2026"}
    coin = {"id": "bitcoin", "label": "Bitcoin", "unit": "USD", "value": "46650.01", "at": "2027-01-02T21:52:55+07:00", "live": True, "change_pct": "-0.0867", "reason": None}
    none = {"id": "wti", "label": "Dầu WTI", "unit": "USD/thùng", "value": None, "at": None, "live": False, "change_pct": None, "reason": "Chưa có số trong kho"}
    return {"read_at": "2027-01-02T21:52:03+07:00", "late": False, "unread": [], "headlines": [head] * 5, "prices": [price, coin, none], **over}


def test_the_war_gives_three_headlines_and_prices_against_the_days_before_it():
    out = text(Intent("war"), macro__war=war())
    assert out.count("Tàu dầu bị chặn") == 3
    assert "• Tàu dầu bị chặn (Tuổi Trẻ, 20:24 02/01; mới một báo)\nhttps://example.vn/a" in out
    assert "Dầu Brent 90,33 USD/thùng (31/12/2026): chưa có số mới sau 31/12/2026." in out
    assert "Bitcoin 46.650,01 USD (lúc 21:52 02/01): −8,7%." in out and "Dầu WTI: chưa có số trong kho." in out
    assert "Đọc tin lúc 21:52 02/01." in out
    shared = {**war()["headlines"][0], "kinds": [{"label": "Iran bị tấn công", "papers": 5}]}
    assert "; loại tin này có 5 báo đưa)" in text(Intent("war"), macro__war=war(headlines=[shared]))  # the same kind of event, not the same story
    late = text(Intent("war"), macro__war=war(late=True, unread=["BBC"], headlines=[]))
    assert "quá 30 phút chưa đọc lại" in late and "Không đọc được: BBC." in late and "Không có tiêu đề nào lọt bộ lọc." in late
    assert "Chưa đọc tin lần nào." in text(Intent("war"), macro__war=war(read_at=None, late=True, headlines=[]))


def test_an_answer_on_one_public_subject_leads_to_the_others():
    a = answer(Intent("gold"), reader())
    assert [d for row in a.buttons for _, d in row] == ["q:market", "q:macro", "q:war"]


def test_the_market_gives_the_index_multiples_with_their_day_and_their_usual_level():
    multiples = {"from": "2013-01", "pe": {"points": [1], "latest": "9.98", "median": "14.21", "as_of": "2026-12-31"}, "pb": {"points": [1], "latest": "1.68", "median": "1.94", "as_of": "2026-12-30"}}
    out = text(Intent("market"), fairvalue__history__VNINDEX=multiples)
    assert "P/E của VN-Index 9,98 (31/12/2026); trung vị từ 01/2013 là 14,21." in out
    assert "P/B của VN-Index 1,68 (30/12/2026); trung vị từ 01/2013 là 1,94." in out
    none = {"latest": None, "median": None, "as_of": None}
    out = text(Intent("market"), fairvalue__history__VNINDEX={**multiples, "pb": none})
    assert "Chưa có số P/B của VN-Index." in out
    assert "Chưa đọc được P/E, P/B của VN-Index." in text(Intent("market"), market__overview=INDEX)


@pytest.mark.parametrize("ask", ["P/E thị trường", "pe vnindex", "P/B của VN-Index", "định giá thị trường"])
def test_asking_for_the_index_multiples_gives_the_market(ask):
    from investment_agent.services.assistant_words import parse
    assert parse(ask, ["FPT"]).kind == "market"


def test_margin_says_the_quarter_the_debt_and_how_it_stands_against_equity():
    page = {"reason": None, "read_on": "2027-01-02", "record": True, "peak": {"quarter": "2021-12-31", "ratio": "1.3034"}, "waiting": {"quarter": "2026-12-31", "firms": 3},
            "rows": [{"quarter": "2026-09-30", "firms": 60, "loans": "401234000000000.0", "ratio": "0.98", "change": "0.0512", "vnindex": "-0.02"}]}
    a = answer(Intent("margin"), reader(market__margin_loans=page))
    out = "\n".join([a.title, *a.lines])
    assert "Cuối quý III/2026: 401.234 tỷ đồng (60 công ty), +5,1% so với quý trước, cao nhất từ 2021." in out
    assert "Bằng 0,98 lần vốn chủ; cao nhất là 1,30 lần, cuối quý IV/2021." in out
    assert "Quý IV/2026 chưa đủ công ty có số (3 công ty)." in out
    assert "không cho biết áp lực bán giải chấp" in out and a.buttons == PUBLIC
    bare = {**page, "record": False, "peak": None, "waiting": None, "rows": [{**page["rows"][0], "ratio": None, "change": None}]}
    out = text(Intent("margin"), market__margin_loans=bare)
    assert "(60 công ty), so với quý trước chưa so được." in out and "Chưa có tỷ lệ so với vốn chủ." in out
    assert "Chưa có số dư nợ cho vay." in text(Intent("margin"), market__margin_loans={"reason": "x", "rows": []})


@pytest.mark.parametrize("ask", ["Margin đang thế nào", "dư nợ cho vay", "ký quỹ"])
def test_the_words_for_margin(ask):
    from investment_agent.services.assistant_words import parse
    assert parse(ask, ["FPT"]).kind == "margin"
