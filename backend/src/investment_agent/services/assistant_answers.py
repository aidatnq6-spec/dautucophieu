"""The Telegram bot's answers (Hỏi đáp qua Telegram, 02/01/2027): the web assistant's cards as text, from the same internal pages.

read(path, body=None) gives a page's JSON, or None when it could not be read; that is always said, never taken for "nothing to note"."""

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable

from investment_agent.notifications.render import vnd

from .assistant_words import Intent

Buttons = list[list[tuple[str, str]]]
Read = Callable[..., dict | None]

MENU: Buttons = [[("Hôm nay cần để ý gì", "q:today")], [("Danh mục hôm nay", "q:portfolio"), ("Tiền sắp về", "q:money_in")],
                 [("Luận điểm cần xem lại", "q:theses"), ("Bản tin gần nhất", "q:report")], [("Hệ thống có lỗi không", "q:health")]]
UNREAD = "Chưa đọc được {}: phần mềm trên máy chưa trả lời. Thử lại sau ít phút."


@dataclass(frozen=True)
class Answer:
    title: str
    lines: list[str]
    buttons: Buttons = field(default_factory=list)
    parts: list[str] | None = None  # ready messages sent as they are, in place of the title and lines


def _dmy(iso: str) -> str:
    return "/".join(reversed(iso[:10].split("-")))


def _signed(value: str | None, digits: int = 1) -> str:
    if value is None:
        return "chưa có"
    d = (Decimal(str(value)) * 100).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP)
    return f"{'−' if d < 0 else '+' if d > 0 else ''}{abs(d)}%".replace(".", ",")


def _gain(value: str | None) -> str:
    return f"{'+' if value is not None and Decimal(value) > 0 else ''}{vnd(value)}"


def _today(read: Read) -> Answer:
    page, title = read("glance"), "Hôm nay cần để ý"
    if page is None:
        return Answer(title, [UNREAD.format("việc cần để ý")])
    items = page["attention"]["items"]
    lines = [f"{'●' if i['level'] == 'high' else '○'} {i['text']}" for i in items[:6]]
    if len(items) > 6:
        lines.append(f"Còn {len(items) - 6} việc nữa ở Tổng quan.")
    return Answer(title, lines or ["Không có gì cần để ý ngay."])


def _portfolio(read: Read) -> Answer:
    page, title = read("glance"), "Danh mục hôm nay"
    k = page and page["kpis"]
    if not k:
        return Answer(title, [UNREAD.format("danh mục")])
    lines = [f"Giá trị cổ phiếu: {vnd(k['market_value'])} ({k['held_count']} mã), lãi/lỗ so với vốn {_gain(k['unrealized_gain'])}."]
    if k["day_change"] is None:
        lines.append("Chưa có hai phiên đóng cửa để so.")
    else:
        session = f" {_dmy(page['session_date'])}" if page.get("session_date") else ""
        lines.append(f"Phiên{session}: {_gain(k['day_change'])} ({_signed(k['day_change_ratio'], 2)}); VN-Index {_signed(k['vnindex_change_ratio'], 2)}.")
    daily = read("performance-daily")
    last = next((d for d in reversed(daily["days"]) if d["status"] == "ok"), None) if daily else None
    if last and last.get("tickers"):
        lines.append(f"Kéo nhiều nhất ngày {_dmy(last['date'])}: {', '.join(f'''{t['symbol']} {_gain(t['amount'])}''' for t in last['tickers'])}.")
    return Answer(title, lines)


def _money_in(read: Read) -> Answer:
    book, events, lines = read("deposit-book"), read("events"), []
    if book is None:
        lines.append("Chưa đọc được sổ tiết kiệm.")
    else:
        overdue = len(book["calendar"]["overdue"])
        lines.append(f"Sổ tiết kiệm đến hạn trong 90 ngày: {vnd(book['liquidity']['maturing_90d'])}{f'; {overdue} sổ đã quá hạn' if overdue else ''}.")
        lines += [f"Tháng {m['month'][5:]}/{m['month'][:4]}: {m['count']} sổ, gốc {vnd(m['principal'])}, lãi {vnd(m['interest'])}."
                  for m in book["calendar"]["months"][:3]]
    if events is None:
        lines.append("Chưa đọc được lịch cổ tức.")
    else:
        dividends = [e for e in events["upcoming"] if e["held"] and e["kind"] == "dividend_cash"]
        lines += [f"{e['symbol']}: {e['title']}{f''', GDKHQ {_dmy(e['key_date'])}''' if e['key_date'] else ''}{f''', trả {_dmy(e['payout'])}''' if e['payout'] else ''}."
                  for e in dividends[:4]] or ["Chưa có cổ tức tiền mặt sắp về của mã đang nắm."]
    return Answer("Tiền sắp về", lines)


def _theses(read: Read) -> Answer:
    page, title = read("theses"), "Luận điểm cần xem lại"
    if page is None:
        return Answer(title, [UNREAD.format("luận điểm")])
    broken = [t["symbol"] for t in page["theses"] if any(c["status"] == "broken" or c["view"]["state"] == "broken" for c in t["conditions"])]
    overdue = [t["symbol"] for t in page["theses"] if t["progress"] and t["progress"]["overdue"] and not t["progress"]["reached"]]
    lines = [f"Có điều kiện bị phá: {', '.join(broken)}." if broken else "Không luận điểm nào bị phá điều kiện."]
    if overdue:
        lines.append(f"Quá hạn mục tiêu mà chưa đạt: {', '.join(overdue)}.")
    if page["missing"]:
        lines.append(f"Đang nắm nhưng chưa có luận điểm: {', '.join(page['missing'])}.")
    return Answer(title, lines, [[(s, f"s:{s}:thesis") for s in dict.fromkeys(broken + overdue)][:4]] if broken or overdue else [])


def _report(read: Read) -> Answer:
    page, title = read("reports"), "Bản tin phiên gần nhất"
    if page is None:
        return Answer(title, [UNREAD.format("bản tin")])
    if not page["reports"]:
        return Answer(title, ["Chưa có bản tin nào."])
    brief = read("notifications/preview", {"report_id": page["reports"][0]["report_id"]})
    return Answer(title, [], parts=brief["parts"]) if brief else Answer(title, [UNREAD.format("bản tin")])


def _health(read: Read) -> Answer:
    page = read("system-health")
    if page is None:
        return Answer("Tình trạng hệ thống", [UNREAD.format("tình trạng hệ thống")])
    if page["ok"]:
        return Answer("Hệ thống ổn", [f"Lượt chạy gần nhất xong {_dmy(page['last_finish'])}." if page["last_finish"] else "Chưa thấy lượt chạy nào xong."])
    return Answer(f"Có {len(page['problems'])} vấn đề", [f"{p['label']}: {p['detail'].rstrip('.')}." for p in page["problems"]])


def _stock(symbol: str, focus: str, read: Read) -> Answer:
    buttons = [[(label, f"s:{symbol}:{key}") for label, key in (("Định giá", "valuation"), ("Sự kiện", "events"), ("Luận điểm", "thesis")) if key != focus]]
    page = read("watchlist")
    if page is None:
        return Answer(symbol, [UNREAD.format("giá")], buttons)
    row = next((r for r in page["rows"] if r["ticker"] == symbol), None)
    if row is None:
        return Answer(symbol, [f"{symbol} không có trong danh sách theo dõi."])
    lines = [f"Giá {vnd(row['close'])}{f''' ({_dmy(row['date'])})''' if row['date'] else ''}: phiên {_signed(row['change_1d'], 2)}, "
             f"20 phiên {_signed(row['change_20d'])}{' · đang nắm' if row['held'] else ''}."]
    if focus == "price":
        return Answer(symbol, lines, buttons)
    m = read(f"stock/{symbol}/model")
    if m is None:
        lines.append(UNREAD.format({"valuation": "định giá", "thesis": "luận điểm", "events": "sự kiện"}[focus]))
    elif focus == "valuation":
        found = [*(m["facts"].get("valuation") or []),
                 *(f"{b['name']}: {vnd(b['low'])} – {vnd(b['high'])}{f''' (giữa {vnd(b['mid'])})''' if b['mid'] else ''}." for b in m["bands"]["rows"][:3])]
        lines += found or ["Chưa có số định giá."]
    elif focus == "thesis":
        s = m["scenarios"]
        lines.append(f"Giá kỳ vọng {vnd(s['expected'])} ({_signed(s['upside'])})." if s and s["expected"] else "Chưa nhập kịch bản.")
        lines.append("Đèn: {good} tốt, {watch} theo dõi, {bad} xấu.".format(**m["lights"]))
    else:
        coming = [*(c for c in m["catalysts"] if not c["done"]), *m["auto_catalysts"]][:4]
        lines += [f"{c['when']}: {c['text'].rstrip('.')}." for c in coming] or ["Chưa có sự kiện sắp tới."]
    return Answer(symbol, lines, buttons)


ANSWERS = {"today": _today, "portfolio": _portfolio, "money_in": _money_in, "theses": _theses, "report": _report, "health": _health}


def answer(intent: Intent, read: Read) -> Answer:
    if intent.kind == "stock":
        return _stock(intent.symbol, intent.focus, read)
    if intent.kind in ANSWERS:
        return ANSWERS[intent.kind](read)
    return Answer("Mình chưa hiểu câu này", ["Thử nhắn một mã đang theo dõi (FPT), \"định giá HPG\", \"cổ tức KDH\", \"sổ nào sắp đáo hạn\", hoặc bấm một nút."], MENU)
