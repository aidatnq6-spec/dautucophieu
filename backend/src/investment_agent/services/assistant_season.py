"""Mùa báo cáo in Telegram (02/01/2027): the page's own view (services/earnings_season.py) as text, for the season and for one ticker."""

from decimal import ROUND_HALF_UP, Decimal

from investment_agent.notifications.render import _num

from .assistant_cards import UNREAD, Answer, Read, dmy, signed

SHOWN_NEW, SHOWN_WAITING, SHOWN_NAMES = 8, 12, 10
NONE_YET = "Chưa có báo cáo quý nào của danh sách theo dõi."
TIMES_ABOVE = 10  # as the web (lib/growth.ts): above +1,000% it says how many times


def _growth(value: str | None) -> str:
    if value is None:
        return "chưa so được"
    d = Decimal(value)
    return f"gấp {_num((d + 1).quantize(Decimal(1), ROUND_HALF_UP), 0)} lần" if d > TIMES_ABOVE else signed(value)


def _whole(ratio: str) -> str:
    return f"{_num(abs(Decimal(ratio)) * 100, 0)}%"


def _profit(npat: str | None) -> str:
    if npat is None:
        return "chưa có số lợi nhuận"
    billions = Decimal(npat) / 10**9
    return f"{'lỗ' if billions < 0 else 'lãi'} {_num(abs(billions), 1).removesuffix(',0')} tỷ"


def _names(items: list[str], shown: int) -> str:
    return ", ".join(items[:shown]) + (f" và {len(items) - shown} mã nữa" if len(items) > shown else "")


def _waiting(w: dict) -> str:
    return f"{w['symbol']} ({dmy(w['posted_ago']) if w['posted_ago'] else 'không có ngày'}{', đã quá ngày này' if w['overdue'] else ''})"


def season(read: Read) -> Answer:
    page = read("earnings")
    if page is None:
        return Answer("Mùa báo cáo", [UNREAD.format("mùa báo cáo")])
    if not page["quarter"]:
        return Answer("Mùa báo cáo", [NONE_YET])
    rows = {r["symbol"]: r for r in page["rows"]}
    growth = [Decimal(r["yoy"]) if r["yoy"] is not None else None for r in rows.values() if r["reported"]]
    known = [g for g in growth if g is not None]
    lines = [f"{page['reported']}/{page['watched']} mã theo dõi đã có báo cáo; mới trong 3 ngày: {len(page['fresh'])} mã.",
             f"So cùng kỳ: {sum(g > 0 for g in known)} mã tăng, {sum(g < 0 for g in known)} mã giảm, {len(growth) - len(known)} mã chưa so được."]
    lines += [f"• {s}: {_profit(rows[s]['npat'])}, so cùng kỳ {_growth(rows[s]['yoy'])}." for s in page["fresh"][:SHOWN_NEW]]
    if len(page["fresh"]) > SHOWN_NEW:
        lines.append(f"và {len(page['fresh']) - SHOWN_NEW} mã mới nữa ở trang Mùa báo cáo.")
    if page["waiting"]:
        lines += [f"Chưa có ({len(page['waiting'])}): {_names([_waiting(w) for w in page['waiting']], SHOWN_WAITING)}.",
                  f"Ngày trong ngoặc là ngày VNDirect đưa số {page['label_ago']} lên, không phải ngày công ty công bố."]
    else:
        lines.append(f"Mọi mã theo dõi đã có báo cáo {page['label']}.")
    unread = [s for s in page["review_order"] if not rows[s]["review"]]
    if unread:
        named = [f"{s}{' (có điều kiện bị phá)' if rows[s]['broken'] else ''}" for s in unread]
        lines.append(f"Đang nắm, chưa rà luận điểm: {_names(named, SHOWN_NAMES)}.")
    for kind, label in (("paper_profit", "Lãi chưa thành tiền"), ("cash_above", "Tiền vượt xa lợi nhuận")):
        if found := [c["symbol"] for c in page["cash"] if c["kind"] == kind]:
            lines.append(f"{label}: {_names(found, SHOWN_NAMES)}.")
    first = list(dict.fromkeys([*page["fresh"], *unread]))[:4]
    return Answer(f"Mùa báo cáo {page['label']}", lines, [[(s, f"s:{s}:season") for s in first]] if first else [])


def ticker_lines(symbol: str, page: dict | None) -> list[str]:
    """What the season page says of one watched ticker."""
    if page is None:
        return [UNREAD.format("báo cáo quý")]
    if not page["quarter"]:
        return [NONE_YET]
    r, label = next((x for x in page["rows"] if x["symbol"] == symbol), None), page["label"]
    if r is None or not r["reported"]:
        before = next((w["posted_ago"] for w in page["waiting"] if w["symbol"] == symbol), None)
        return [f"Chưa có báo cáo {label}." + (f" VNDirect đưa số {page['label_ago']} lên ngày {dmy(before)}." if before else "")]
    plan = f"đạt {_whole(r['plan_ratio'])} kế hoạch năm{f''' ({r['plan_label']})''' if r['plan_label'] else ''}" if r["plan_ratio"] else "chưa có số kế hoạch năm"
    lines = [f"{label}: {_profit(r['npat'])} (sau thuế, công ty mẹ), so cùng kỳ {_growth(r['yoy'])}, so quý trước {_growth(r['qoq'])}.",
             f"Lũy kế từ đầu năm so cùng kỳ {_growth(r['ytd_yoy'])}; {plan}."]
    if r["vs_forecast"]:
        lines.append(f"{'Kém' if Decimal(r['vs_forecast']) < 0 else 'Hơn'} {_whole(r['vs_forecast'])} so với dự phóng của bạn.")
    if r["seasonal_share"]:
        lines.append(f"Quý này thường chiếm {_whole(r['seasonal_share'])} lợi nhuận cả năm.")
    kind = next((c["kind"] for c in page["cash"] if c["symbol"] == symbol), None)
    if kind:
        lines.append("Lãi chưa thành tiền: có lãi nhưng tiền kinh doanh âm." if kind == "paper_profit" else "Tiền vượt xa lợi nhuận: tiền kinh doanh từ 2 lần lợi nhuận trở lên.")
    if labels := r["labels"]:
        said = [f"{name}: {', '.join(x['label'] for x in labels[key])}." for key, name in (("on", "Nhãn mới bật"), ("off", "Nhãn đã tắt")) if labels[key]]
        lines.append(f"Chưa so được nhãn: {labels['reason'].rstrip('.')}." if labels["reason"] else " ".join(said) or "Nhãn Chất lượng báo cáo không đổi so với năm trước.")
    if r["broken"]:
        lines.append(f"Điều kiện bị phá: {'; '.join(r['broken'])}.")
    if r["held"]:
        lines.append(f"Đã rà: {page['verdicts'].get(r['review'], r['review'])}." if r["review"] else "Chưa rà luận điểm sau báo cáo này.")
    if r["posted"]:
        lines.append(f"VNDirect đưa số lên ngày {dmy(r['posted'])}.")
    return lines
