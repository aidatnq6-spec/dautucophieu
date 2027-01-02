"""The Telegram bot's answers on public subjects (Hỏi đáp qua Telegram, bước 2, 02/01/2027): market, macro, gold, war, from the app's own pages.

Every figure carries its day or hour, and each page that could not be read is named alone: the rest of the answer still stands."""

from decimal import Decimal

from investment_agent.notifications.render import _num

from .assistant_cards import PUBLIC, UNREAD, Answer, Buttons, Read, dmy, signed


def _others(kind: str) -> Buttons:
    return [[b for row in PUBLIC for b in row if b[1] != f"q:{kind}"]]


def _clock(iso: str) -> str:
    return f"{iso[11:16]} {dmy(iso)[:5]}"


def _at(iso: str) -> str:
    """A day as 31/12/2026, a moment as "lúc 21:52 02/01"."""
    return f"lúc {_clock(iso)}" if "T" in iso else dmy(iso)


def _rows(macro: dict) -> dict[str, dict]:
    return {r["id"]: r for r in macro["rows"] if r["value"] is not None}


def _index_line(page: dict | None) -> str:
    if page is None:
        return "Chưa đọc được VN-Index."
    i = page["index"]
    if not i or i["close"] is None:
        return "Chưa có số VN-Index."
    line = f"VN-Index {_num(i['close'])} ({dmy(i['date'])}): phiên {signed(i['change_1d'], 2)}, 20 phiên {signed(i['change_20d'])}"
    return f"{line}; {'trên' if i['above_ma20'] else 'dưới'} trung bình 20 phiên ({_num(i['ma20'])})." if i["ma20"] is not None else f"{line}."


def _multiple_lines(page: dict | None) -> list[str]:
    if page is None:
        return ["Chưa đọc được P/E, P/B của VN-Index."]
    lines = []
    for key, name in (("pe", "P/E"), ("pb", "P/B")):
        m = page[key]
        since = f"{page['from'][5:]}/{page['from'][:4]}" if page["from"] else ""
        lines.append(f"{name} của VN-Index {_num(m['latest'])} ({dmy(m['as_of'])}); trung vị từ {since} là {_num(m['median'])}." if m["latest"] is not None
                     else f"Chưa có số {name} của VN-Index.")
    return lines


def _breadth_line(page: dict | None) -> str:
    if page is None:
        return "Chưa đọc được độ rộng của sàn."
    month, over = next((m for m in page.get("moves") or [] if m["sessions"] == 20), None), page.get("above_ma50")
    if not month or not over:
        return "Chưa có số độ rộng của sàn."
    return (f"Cả sàn HOSE: {over['above']}/{over['counted']} mã trên trung bình 50 phiên; 20 phiên qua {month['up']} mã tăng, {month['down']} mã giảm "
            f"(đến {dmy(page['end'])}).")


def _flow_lines(macro: dict | None) -> list[str]:
    if macro is None:
        return ["Chưa đọc được giá trị giao dịch, khối ngoại."]
    rows = _rows(macro)
    value, foreign = rows.get("vnindex_value"), rows.get("foreign_net")
    if value:
        before = f", số trước {_num(value['previous'], 0)} tỷ" if value["previous"] else ""
        lines = [f"Giá trị giao dịch {_num(value['value'], 0)} tỷ đồng ({dmy(value['date'])}){before}."]
    else:
        lines = ["Chưa có số giá trị giao dịch."]
    if foreign:
        net = Decimal(foreign["value"])
        lines.append(f"Khối ngoại {'bán' if net < 0 else 'mua'} ròng {_num(abs(net), 0)} tỷ đồng ({dmy(foreign['date'])}).")
    else:
        lines.append("Chưa có số khối ngoại.")
    return lines


def market(read: Read) -> Answer:
    lines = [_index_line(read("market/overview")), *_multiple_lines(read("fairvalue/history/VNINDEX")), _breadth_line(read("market/breadth")), *_flow_lines(read("macro"))]
    asia = read("macro/asia")
    lines.append("Chưa đọc được chỉ số châu Á." if asia is None else asia.get("line") or "Chưa có số chỉ số châu Á.")
    return Answer("Thị trường", lines, _others("market"))


def _quarter(end: str) -> str:
    return f"quý {('I', 'II', 'III', 'IV')[(int(end[5:7]) - 1) // 3]}/{end[:4]}"


def margin(read: Read) -> Answer:
    page, title = read("market/margin-loans"), "Dư nợ cho vay của công ty chứng khoán (margin)"
    if page is None:
        return Answer(title, [UNREAD.format("dư nợ cho vay")], PUBLIC)
    if page["reason"] or not page["rows"]:
        return Answer(title, ["Chưa có số dư nợ cho vay."], PUBLIC)
    r, peak = page["rows"][0], page["peak"]
    change = f"{signed(r['change'])} so với quý trước" if r["change"] is not None else "so với quý trước chưa so được"
    lines = [f"Cuối {_quarter(r['quarter'])}: {_num(Decimal(r['loans']) / 10**9, 0)} tỷ đồng ({r['firms']} công ty), {change}{', cao nhất từ 2021' if page['record'] else ''}."]
    if r["ratio"] is None:
        lines.append("Chưa có tỷ lệ so với vốn chủ.")
    else:
        top = f"; cao nhất là {_num(peak['ratio'])} lần, cuối {_quarter(peak['quarter'])}" if peak else ""
        lines.append(f"Bằng {_num(r['ratio'])} lần vốn chủ{top}.")
    if waiting := page["waiting"]:
        lines.append(f"Q{_quarter(waiting['quarter'])[1:]} chưa đủ công ty có số ({waiting['firms']} công ty).")
    return Answer(title, [*lines, "Gồm cả ứng trước tiền bán. Số chỉ có vào cuối quý, không cho biết áp lực bán giải chấp từng phiên."], PUBLIC)


def _summary_line(r: dict) -> str:
    label, why = f"{'⚠ ' if r['canh_bao'] else ''}{r['ten']}: {r['nhan'] or 'chưa có'}", (r["ly_do"] or "").rstrip(".")
    if not r["so"]:
        return f"{label}. {why or 'Không rõ lý do'}."
    return f"{label}{f' ({why})' if why else ''}. {r['so'].rstrip('.')} ({r['ky']}{', số đã cũ' if r['cu'] else ''})."


def macro(read: Read) -> Answer:
    page = read("macro/summary")
    lines = [UNREAD.format("vĩ mô")] if page is None else [_summary_line(r) for r in page["dong"]] or ["Chưa có số vĩ mô."]
    return Answer("Vĩ mô", lines, _others("macro"))


def _price(p: dict) -> str:
    """One price of the war board; its change is against the last figure before 01/01/2027."""
    reason = p["reason"] and p["reason"][0].lower() + p["reason"][1:].rstrip(".")
    if p["value"] is None:
        return f"{p['label']}: {reason or 'chưa có số'}."
    change = signed(p["change_pct"]) if p["change_pct"] is not None else reason or "chưa so được"
    return f"{p['label']} {_num(p['value'], 0 if p['unit'] == 'đồng' else 2)} {p['unit']} ({_at(p['at'])}): {change}."


def _shop_line(r: dict) -> str:
    line = f"{r['kind']}: mua {_num(r['buy'], 0)}, bán {'chưa có' if r['sell'] is None else _num(r['sell'], 0)} ({_clock(r['as_of'])})"
    if r["before"] is None:
        return f"{line}."
    moved = Decimal(r["before"]["buy"])  # already the change since that day
    return f"{line}; giá mua {_num(moved, 0, sign=True) if moved else 'không đổi'} so với {dmy(r['before']['date'])}."


def gold(read: Read) -> Answer:
    shops, world, series = read("macro/gold-prices"), read("macro/war"), read("macro")
    if shops is None:
        lines = ["Chưa đọc được giá trong nước."]
    elif not shops["rows"]:
        lines = ["Chưa có giá trong nước."]
    else:
        asked = [r for r in shops["rows"] if "miếng SJC" in r["kind"] or ("nhẫn tròn" in r["kind"].lower() and "999" in r["kind"])]
        lines = ["Giá trong nước, đồng/chỉ:", *map(_shop_line, asked or shops["rows"][:3])]
    if world is None:
        lines.append("Chưa đọc được giá thế giới.")
    else:
        ounce = next((p for p in world["prices"] if p["id"] == "gold"), None)
        since = " so với trước 01/01/2027." if ounce and ounce["change_pct"] is not None else "."
        lines.append(_price(ounce)[:-1] + since if ounce else "Chưa có giá thế giới.")
    if series is None:
        lines.append("Chưa đọc được chênh lệch SJC.")
    elif gap := _rows(series).get("sjc_gap_pct"):
        points = Decimal(gap["value"])
        lines.append(f"Vàng miếng SJC {'thấp' if points < 0 else 'cao'} hơn giá thế giới quy đổi {_num(abs(points))}% ({dmy(gap['date'])}).")
    else:
        lines.append("Chưa có số chênh lệch SJC.")
    return Answer("Vàng", lines, _others("gold"))


def _headline(h: dict) -> str:
    papers = max((k["papers"] for k in h["kinds"]), default=1)
    return f"• {h['title']} ({h['source']}, {_clock(h['published'])}; {f'loại tin này có {papers} báo đưa' if papers > 1 else 'mới một báo'})\n{h['url']}"


def war(read: Read) -> Answer:
    page, title = read("macro/war"), "Chiến sự Trung Đông"
    if page is None:
        return Answer(title, [UNREAD.format("tin chiến sự")], _others("war"))
    lines = [_headline(h) for h in page["headlines"][:3]]
    if page["read_at"] is None:
        lines.append("Chưa đọc tin lần nào.")
    else:
        if not lines:
            lines.append("Không có tiêu đề nào lọt bộ lọc.")
        lines.append(f"Đọc tin {_at(page['read_at'])}{', quá 30 phút chưa đọc lại' if page['late'] else ''}.")
    if page["unread"]:
        lines.append(f"Không đọc được: {', '.join(page['unread'])}.")
    return Answer(title, [*lines, "", "Giá so với trước 01/01/2027:", *map(_price, page["prices"])], _others("war"))
