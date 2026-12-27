"""Luận điểm đầu tư: why the owner bought a held ticker and the measurable conditions that would tell them they were wrong.

Each condition reads only stored facts; a fact that is missing makes the condition "unknown" with the reason, never passed or
broken. Prices in the facts are in đồng; a close_below level is typed in thousand đồng, as on the price board. Nothing here
says to sell: the owner decides."""

import uuid
from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from statistics import median

from investment_agent.domain.bad_signs import SIGN_VI, many, signs_through
from investment_agent.domain.drawdown import max_drawdown
from investment_agent.domain.moving_averages import WEEKLY, sma, week_states, weeks
from investment_agent.domain.swings import next_changes, swings
from investment_agent.market.indicators import macd
from investment_agent.notifications.render import _num

REASONS = ("cheap", "earnings", "trend", "industry", "fomo")
REASON_VI = {"cheap": "Giá rẻ so với định giá", "earnings": "Kết quả kinh doanh tốt", "trend": "Xu hướng giá đẹp",
             "industry": "Câu chuyện ngành", "fomo": "Sợ bỏ lỡ"}
# kind: (label, params, scope, companies it applies to); scope "price" is checked during the session, "data" after the close.
KINDS = {
    "loss_vs_cost": ("Lỗ so với giá vốn", ("pct",), "price", None),
    "close_below": ("Giá đóng cửa dưới mức", ("level",), "data", None),
    "above_fair": ("Giá vượt mức hợp lý", ("pct",), "data", None),
    "fair_cut": ("Mức hợp lý bị hạ", ("pct",), "data", None),
    "f_score": ("F-Score thấp", ("n",), "data", "other"),
    "health_weak": ("Điểm sức khỏe yếu", (), "data", "financial"),
    "profit_drop": ("Lợi nhuận quý giảm so với cùng kỳ", ("n",), "data", None),
    "macd_weekly": ("MACD tuần cắt xuống", (), "data", None),
    "dow_not_up": ("Xu hướng đỉnh, đáy không còn tăng", (), "data", None),  # owner, 27/12/2026
    "dow_down": ("Xu hướng đỉnh, đáy chuyển sang giảm", (), "data", None),
    "week_down": ("Tuần xác nhận giảm (giá < MA6 < MA10)", (), "data", None),  # DHE Bài 03 (owner, 27/12/2026)
    "signs_three": ("Từ 3 trong 4 dấu hiệu xấu", (), "data", None),  # DHE Bài 09 (owner, 27/12/2026)
    "chain_headwind": ("Chuỗi giá trị chuyển sang bất lợi", (), "data", None),
    "insider_sell": ("Người nội bộ hoặc cổ đông lớn bán", (), "data", None),
    "forensic_flag": ("M-Score hoặc F-Score Dechow bật", (), "data", "other"),  # Chất lượng báo cáo (owner, 12/12/2026)
}
DOW = ("dow_not_up", "dow_down")
ADJUSTED = (*DOW, "week_down", "signs_three")  # read from the long store, whose past follows dividends and splits
WEEK_VI = {"up": "xác nhận tăng", "down": "xác nhận giảm", "open": "chưa xác nhận"}
TREND_VI = {"up": "tăng", "down": "giảm", "mixed": "lẫn lộn", None: "chưa rõ"}
LEVEL_VI = {"strong": "mạnh", "medium": "trung bình", "weak": "yếu"}
LIMITS = {"pct": (Decimal(1), Decimal(90)), "n": {"f_score": (0, 8), "profit_drop": (1, 4)}}
MAX_CONDITIONS = 10


class ThesisError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def _dec(value) -> Decimal | None:
    try:
        d = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    return d if d.is_finite() else None


def _k(value: Decimal) -> str:
    """Đồng as thousand đồng with two decimals, as the price board shows them."""
    return _num(value / 1000, 2)


def _result(state: str, reading: str | None = None, reason: str | None = None) -> dict:
    return {"state": state, "reading": reading, "reason": reason}


def _unknown(reason: str) -> dict:
    return _result("unknown", None, reason)


def _weekly_macd(daily: list[tuple[date, float]]) -> list[tuple[date, float, float]]:
    """(week's Monday, macd, signal) on the last close of each week."""
    weeks: dict[date, float] = {}
    for day, close in daily:
        weeks[day - timedelta(days=day.weekday())] = close
    keys = sorted(weeks)
    line, signal = macd([weeks[k] for k in keys])
    return [(k, a, s) for k, a, s in zip(keys, line, signal) if a is not None and s is not None]


def _trend_changes(states: list, kind: str) -> list[int]:
    """The sessions at which the Dow trend stopped being up (dow_not_up) or became down (dow_down)."""
    return [i for i in range(1, len(states)) if (states[i - 1] == "up" != states[i] if kind == "dow_not_up" else states[i] == "down" != states[i - 1])]


def _dow(cond: dict, daily: list | None) -> dict:
    """Broken by a change since the day it was set; a ticker already there when it was set waits for the next one."""
    if not daily:
        return _unknown("Kho giá dài hạn chưa có mã này")
    closes = [float(c) for _, c in daily]
    states = swings(closes)["state"]
    now = states[-1]
    if now is None:
        return _unknown("Chưa đủ hai đỉnh và hai đáy để gọi tên xu hướng")
    kind = cond["kind"]
    met = now != "up" if kind == "dow_not_up" else now == "down"
    since = [i for i in _trend_changes(states, kind) if daily[i][0].isoformat() >= cond["set_on"]]
    if met and since:
        return _result("broken", f"chuyển sang {TREND_VI[states[since[-1]]]} từ {daily[since[-1]][0].strftime('%d/%m/%Y')}, giá đóng cửa {_num(Decimal(str(closes[-1])), 2)}")
    if met:
        return _result("ok", f"đang {TREND_VI[now]} từ trước khi đặt; chỉ tính từ lần {'tăng kế tiếp' if kind == 'dow_not_up' else 'chuyển sang giảm kế tiếp'}")
    below = next_changes(closes)["below"]
    level = f"; đóng cửa dưới {_num(Decimal(str(below['price'])), 2)} thì chuyển sang {TREND_VI[below['state']]}" if below else ""
    return _result("ok", f"đang {TREND_VI[now]}{level}")


def _finished_weeks(daily: list) -> list[tuple[int, date, float]]:
    """The long store is written after the session, so a week is finished once its Friday is stored; one without a Friday, once the next begins."""
    return weeks(daily, datetime.combine(daily[-1][0], time(23))) if daily else []


def _week_falls(closes: list[float]) -> list[int]:
    states = week_states(closes)
    return [k for k in range(1, len(states)) if states[k] == "down" and states[k - 1] not in ("down", None)]


def _week_down(cond: dict, daily: list | None) -> dict:
    """Broken by a week that turned to "down" since the day it was set; a ticker already there waits for the next time, as with the Dow trend."""
    if not daily:
        return _unknown("Kho giá dài hạn chưa có mã này")
    done = _finished_weeks(daily)
    closes = [float(v) for *_, v in done]
    states = week_states(closes)
    if not states or states[-1] is None:
        return _unknown("Chưa đủ 10 tuần giá để tính MA10 tuần")
    until = lambda k: daily[done[k][0]][0]  # noqa: E731 - the week's last session
    fast, slow = (_num(Decimal(str(sma(closes, n)[-1])), 2) for n in WEEKLY)
    reading = f"tuần đến {until(-1).strftime('%d/%m/%Y')}: {WEEK_VI[states[-1]]}, giá {_num(Decimal(str(closes[-1])), 2)}, MA6 {fast}, MA10 {slow}"
    if states[-1] != "down":
        return _result("ok", reading)
    turned = [k for k in _week_falls(closes) if until(k).isoformat() >= cond["set_on"]]
    if turned:
        return _result("broken", f"{reading}; bắt đầu từ tuần đến {until(turned[-1]).strftime('%d/%m/%Y')}")
    return _result("ok", f"{reading}; đã vậy từ trước khi đặt nên chỉ tính từ lần xác nhận giảm kế tiếp")


QUIET = 20  # measured 27/12/2026: every single arrival (8 a year a ticker) says nothing; after 20 quiet sessions (2 a year) what follows is worse


def _signs(daily: list) -> list[dict]:
    """The four signs of Sáu bước at every session."""
    closes = [float(c) for _, c in daily]
    return [found for *_, found in signs_through(closes, _finished_weeks(daily), swings(closes)["pivots"], range(len(closes)))]


def _sign_starts(told: list[dict]) -> list[int]:
    """The sessions at which three of the four signs were reached after QUIET sessions without: the old low and the room come and go by the day."""
    met = [many(f) for f in told]
    return [i for i in range(1, len(met)) if met[i] and met[i - 1] is False and not any(met[max(0, i - QUIET):i])]


def _signs_three(cond: dict, daily: list | None) -> dict:
    """Broken by reaching three signs since the day it was set; a ticker already there waits for the next time, as with the falling week."""
    if not daily:
        return _unknown("Kho giá dài hạn chưa có mã này")
    told = _signs(daily)
    if many(told[-1]) is None:
        return _unknown("Chưa đủ giá để xét đủ bốn dấu hiệu")
    on = [SIGN_VI[k] for k, v in told[-1].items() if v]
    reading = f"phiên {daily[-1][0].strftime('%d/%m/%Y')}: {len(on)}/4 dấu hiệu xấu" + (f" ({', '.join(on)})" if on else "")
    if not many(told[-1]):
        return _result("ok", reading)
    since = [i for i in _sign_starts(told) if daily[i][0].isoformat() >= cond["set_on"]]
    if since:
        return _result("broken", f"{reading}; đủ từ 3 dấu hiệu từ {daily[since[-1]][0].strftime('%d/%m/%Y')}")
    return _result("ok", f"{reading}; đã có trong 20 phiên trước khi đặt nên chỉ tính từ lần kế tiếp")


def evaluate(cond: dict, facts: dict) -> dict:
    kind, p = cond["kind"], cond.get("params", {})
    if kind == "loss_vs_cost":
        price, cost = facts.get("price"), facts.get("cost")
        if price is None:
            return _unknown("Chưa có giá khớp")
        if not cost:
            return _unknown("Chưa có giá vốn trong sổ")
        change = price / cost - 1
        reading = f"giá {_k(price)} so với giá vốn {_k(cost)} ({_num(change * 100, 1, sign=True)}%)"
        return _result("broken" if price <= cost * (1 - Decimal(p["pct"]) / 100) else "ok", reading)
    if kind == "close_below":
        close = facts.get("close")
        if close is None:
            return _unknown("Chưa có giá đóng cửa")
        level = Decimal(p["level"]) * 1000
        return _result("broken" if close < level else "ok", f"giá đóng cửa {_k(close)}, mức {_k(level)}")
    if kind in ("above_fair", "fair_cut"):
        fair = facts.get("fair")
        if fair is None:
            return _unknown("Chưa có mức hợp lý (định giá tham khảo)")
        pct = Decimal(p["pct"]) / 100
        if kind == "above_fair":
            price = facts.get("price")
            if price is None:
                return _unknown("Chưa có giá")
            return _result("broken" if price >= fair * (1 + pct) else "ok", f"giá {_k(price)}, mức hợp lý {_k(fair)}")
        before = _dec(cond.get("fair_at_set"))
        if not before:
            return _unknown("Không có mức hợp lý lúc đặt điều kiện")
        return _result("broken" if fair < before * (1 - pct) else "ok", f"mức hợp lý {_k(fair)}, lúc đặt {_k(before)}")
    if kind in ("f_score", "health_weak"):
        q = facts.get("quality")
        wanted = "f_score" if kind == "f_score" else "health"
        if not q or q.get("kind") != wanted:
            return _unknown(facts.get("quality_reason") or ("Chưa có F-Score" if kind == "f_score" else "Chưa có Điểm sức khỏe"))
        if kind == "f_score":
            return _result("broken" if q["score"] <= int(p["n"]) else "ok", f"F-Score {q['score']} (năm {q['year']}), ngưỡng {p['n']}")
        if q.get("level") is None:
            return _unknown("Điểm sức khỏe chưa đủ tiêu chí để xếp mức")
        return _result("broken" if q["level"] == "weak" else "ok", f"Điểm sức khỏe {q['score']} ({q['year']}), mức {LEVEL_VI.get(q['level'], q['level'])}")
    if kind == "forensic_flag":
        signs = {x["id"]: x for x in facts.get("quality_signs") or [] if x.get("id") in ("m_score", "dechow_f")}
        if not any(x.get("flag") is not None for x in signs.values()):
            return _unknown(facts.get("quality_reason") or "Chưa tính được M-Score và F-Score Dechow")
        parts = []
        # Gộp M-Score (13/12/2026): M-Score is on from two of five years, its value the latest year's, which may not have been scored
        for id_, name, cut in (("m_score", "M-Score", "−1,78 từ 2/5 năm"), ("dechow_f", "F-Score Dechow", "1,85")):
            x = signs.get(id_) or {}
            value = f"{name} {_num(Decimal(x['value']), 2)}" if x.get("value") is not None else f"{name} năm gần nhất chưa tính được"
            parts.append(f"{name} chưa tính được" if x.get("flag") is None else f"{value} ({'bật' if x['flag'] else 'không bật'}, ngưỡng {cut})")
        return _result("broken" if any(x.get("flag") for x in signs.values()) else "ok", "; ".join(parts))
    if kind == "profit_drop":
        quarters = facts.get("quarters") or {}
        latest = sorted(quarters)[-int(p["n"]):] if quarters else []
        pairs = []
        for q in latest:
            year, _, part = q.partition("-")
            before = quarters.get(f"{int(year) - 1}-{part}")
            if before is None:
                return _unknown("Thiếu lợi nhuận quý cùng kỳ năm trước")
            pairs.append((q, quarters[q], before))
        if len(pairs) < int(p["n"]):
            return _unknown("Chưa đủ quý có lợi nhuận")
        reading = "; ".join(f"{q}: {_num(now / 10**9, 1)} tỷ so với {_num(before / 10**9, 1)} tỷ" for q, now, before in pairs)
        return _result("broken" if all(now < before for _, now, before in pairs) else "ok", reading)
    if kind == "macd_weekly":
        weekly = _weekly_macd(facts.get("daily") or [])
        if len(weekly) < 2:
            return _unknown("Chưa đủ nến tuần để tính MACD")
        set_week = date.fromisoformat(cond["set_on"])
        set_week -= timedelta(days=set_week.weekday())
        _, line, signal = weekly[-1]
        crossed = any(a < s and pa >= ps for (_, pa, ps), (k, a, s) in zip(weekly, weekly[1:]) if k >= set_week)
        return _result("broken" if line < signal and crossed else "ok", f"MACD tuần {_num(line, 2)}, tín hiệu {_num(signal, 2)}")
    if kind in DOW:
        return _dow(cond, facts.get("adjusted"))
    if kind == "week_down":
        return _week_down(cond, facts.get("adjusted"))
    if kind == "signs_three":
        return _signs_three(cond, facts.get("adjusted"))
    if kind == "chain_headwind":
        chains = facts.get("chains")
        if not chains:
            return _unknown("Mã không thuộc chuỗi giá trị nào")
        if "headwind" in chains:
            return _result("broken", "ít nhất một chuỗi giá trị của mã đang bất lợi")
        if all(c in (None, "insufficient") for c in chains):
            return _unknown("Chuỗi giá trị chưa duyệt hoặc thiếu dữ liệu")
        return _result("ok", "không chuỗi nào bất lợi")
    if kind == "insider_sell":
        deals = facts.get("insider_deals")
        if deals is None:
            return _unknown("Chưa đọc được thông báo giao dịch nội bộ")
        sells = sorted((d for d in deals if d.get("kind") == "Bán" and d.get("date", "") > cond["set_on"]), key=lambda d: d["date"], reverse=True)
        if not sells:
            return _result("ok", "không có thông báo bán mới sau ngày đặt")
        return _result("broken", f"{len(sells)} thông báo bán sau ngày đặt, gần nhất {sells[0]['date']}: {sells[0].get('title') or ''}".rstrip(": "))
    raise ThesisError("invalid_condition", "Loại điều kiện không hợp lệ.")


def _param(kind: str, name: str, raw) -> str:
    if name == "pct":
        d = _dec(raw)
        low, high = LIMITS["pct"]
        if d is None or not low <= d <= high:
            raise ThesisError("invalid_condition", "Tỷ lệ cần từ 1 đến 90 (%).")
        return format(d.normalize(), "f")
    if name == "level":
        d = _dec(raw)
        if d is None or d <= 0 or len(str(raw)) > 16:
            raise ThesisError("invalid_condition", "Mức giá cần là số dương (nghìn đồng), ví dụ 48,5.")
        return format(d.normalize(), "f")
    low, high = LIMITS["n"][kind]
    if isinstance(raw, bool) or not isinstance(raw, int) or not low <= raw <= high:
        raise ThesisError("invalid_condition", f"Số cần từ {low} đến {high}.")
    return raw


def validate_condition(raw: dict, *, company: str | None) -> dict:
    kind = raw.get("kind") if isinstance(raw, dict) else None
    if kind not in KINDS:
        raise ThesisError("invalid_condition", "Loại điều kiện không hợp lệ.")
    label, names, _, applies = KINDS[kind]
    if applies is not None and company is not None and company != applies:
        raise ThesisError("not_applicable", f"“{label}” không áp dụng cho loại doanh nghiệp này.")
    params = raw.get("params") or {}
    return {"id": uuid.uuid4().hex[:12], "kind": kind, "params": {n: _param(kind, n, params.get(n)) for n in names}}


HORIZON = 126  # sessions, about six months
MIN_OCCURRENCES = 5


def scenario(points: list, *, price: Decimal | None, shares: int) -> dict | None:
    """The deepest fall in the stored history and what it would cost the position now if it happened again — a scenario."""
    deepest = max_drawdown(points)
    if deepest is None:
        return None
    loss = None if price is None else format((price * shares * -Decimal(deepest["depth"])).quantize(Decimal(1)), "f")
    return {"depth": deepest["depth"], "peak": deepest["peak"], "trough": deepest["trough"], "loss": loss}


def _occurrences(points: list, kind: str, params: dict) -> list[int] | None:
    closes = [c for _, c in points]
    if kind == "close_below":
        level = float(params["level"])
        return [i for i in range(1, len(closes)) if closes[i] < level <= closes[i - 1]]
    if kind == "macd_weekly":
        days = [d.date() if isinstance(d, datetime) else d for d, _ in points]
        weekly = _weekly_macd(list(zip(days, closes)))
        crosses = {k for (_, pa, ps), (k, a, s) in zip(weekly, weekly[1:]) if a < s and pa >= ps}
        last_of_week: dict[date, int] = {}
        for i, d in enumerate(days):
            last_of_week[d - timedelta(days=d.weekday())] = i
        return sorted(last_of_week[k] for k in crosses)
    if kind in DOW:
        return _trend_changes(swings(closes)["state"], kind)
    if kind == "week_down":
        done = _finished_weeks([(d.date() if isinstance(d, datetime) else d, c) for d, c in points])
        return [done[k][0] for k in _week_falls([c for *_, c in done])]
    if kind == "signs_three":
        return _sign_starts(_signs([(d.date() if isinstance(d, datetime) else d, c) for d, c in points]))
    return None


def similar(points: list, kind: str, params: dict, horizon: int = HORIZON) -> dict | None:
    """Past times this ticker first met the condition (at least `horizon` sessions apart) and the median change `horizon`
    sessions later; under five times the median is withheld. None when the condition has no price history to look at."""
    found = _occurrences([p for p in points if p[1] > 0], kind, params)
    if found is None:
        return None
    closes = [c for _, c in points if c > 0]
    changes, last = [], None
    for i in found:
        if (last is None or i - last >= horizon) and i + horizon < len(closes):
            changes.append(closes[i + horizon] / closes[i] - 1)
            last = i
    if len(changes) < MIN_OCCURRENCES:
        return {"count": len(changes), "median": None, "horizon": horizon}
    return {"count": len(changes), "median": format(Decimal(str(median(changes))).quantize(Decimal("0.0001"), ROUND_HALF_UP), "f"),
            "horizon": horizon}


STEP = Decimal("0.05")  # a further fall of 5% from the price at the first report is reported again, once per step
MAX_HOLD_DAYS = 90


def _fresh(cond: dict, today: date, fair: str | None) -> dict:
    out = {**cond, "set_on": today.isoformat(), "status": None, "reading": None, "reason": None, "current": None, "broken_on": None,
           "broken_price": None, "broken_reading": None, "sent_first": False, "steps_sent": [], "hold": None}
    if cond["kind"] == "fair_cut":
        out["fair_at_set"] = fair
    return out


TARGET_MAX_RETURN, TARGET_MAX_MONTHS = Decimal(1000), 60
EARLY_SHARE = Decimal("0.5")  # an exit before the horizon with less than half the target return is marked early


def validate_target(raw) -> dict | None:
    """The owner's own target: a return in percent (above 0, at most 1000) and a horizon in whole months (1–60); None when not set."""
    if raw in (None, {}):
        return None
    try:
        ret, months = Decimal(str(raw["return"]).strip().replace(",", ".")), raw["months"]
    except (KeyError, TypeError, ArithmeticError):
        raise ThesisError("invalid_target", "Mục tiêu cần lợi nhuận kỳ vọng (%) và thời hạn (tháng).") from None
    if not ret.is_finite() or not 0 < ret <= TARGET_MAX_RETURN or type(months) is not int or not 1 <= months <= TARGET_MAX_MONTHS:
        raise ThesisError("invalid_target", "Lợi nhuận kỳ vọng từ trên 0 đến 1.000%, thời hạn từ 1 đến 60 tháng.")
    return {"return": format(ret.normalize(), "f"), "months": months}


def _add_months(d: date, months: int) -> date:
    k = d.year * 12 + d.month - 1 + months
    y, m = divmod(k, 12)
    m += 1
    last = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
    return date(y, m, min(d.day, last))


def target_progress(thesis: dict, *, cost: Decimal | None, price: Decimal | None, today: date) -> dict | None:
    """Where an open thesis stands against its target: the gain against the average cost now, the due day and days left."""
    target = thesis.get("target")
    if not target:
        return None
    due = _add_months(date.fromisoformat(target["set_on"]), target["months"])
    gain = price / cost - 1 if price is not None and cost is not None and cost > 0 else None
    return {**target, "due": due.isoformat(), "days_left": max((due - today).days, 0),
            "gain": str(gain.quantize(Decimal("0.0001"), ROUND_HALF_UP)) if gain is not None else None,
            "reached": gain is not None and gain * 100 >= Decimal(target["return"]), "overdue": today > due}


def exit_result(thesis: dict, sells: list[dict], *, closed_on: date) -> dict | None:
    """The realised return of the sales made while the thesis was open (proceeds after fees and tax against the cost they released),
    and whether that exit came before the horizon with less than half the target return. None when nothing was sold in that time."""
    mine = [s for s in sells if thesis["created_on"] <= s["on"] <= closed_on.isoformat()]
    if not mine:
        return None
    proceeds, cost = sum(Decimal(s["proceeds"]) for s in mine), sum(Decimal(s["cost"]) for s in mine)
    ret = proceeds / cost - 1 if cost > 0 else None
    target = thesis.get("target")
    early = None
    if target and ret is not None:
        due = _add_months(date.fromisoformat(target["set_on"]), target["months"])
        early = closed_on < due and ret * 100 < Decimal(target["return"]) * EARLY_SHARE
    return {"return": str(ret.quantize(Decimal("0.0001"), ROUND_HALF_UP)) if ret is not None else None,
            "days": (closed_on - date.fromisoformat(thesis["created_on"])).days, "early": early,
            "target": target["return"] if target else None, "months": target["months"] if target else None}


def new_thesis(symbol: str, validated: dict, *, today: date, snapshot: dict) -> dict:
    """A new thesis from validate_thesis(); snapshot holds the figures at that moment (each may be None)."""
    target = validated.get("target")
    return {"id": uuid.uuid4().hex[:12], "symbol": symbol, "reasons": validated["reasons"], "note": validated["note"],
            "target": {**target, "set_on": today.isoformat()} if target else None,
            "created_on": today.isoformat(), "snapshot": snapshot, "version": 1, "closed_on": None, "history": [],
            "conditions": [_fresh(c, today, snapshot.get("fair")) for c in validated["conditions"]]}


def describe(cond: dict) -> str:
    """The condition as the owner set it, e.g. "Lỗ so với giá vốn (10%)"."""
    p = cond.get("params", {})
    if "pct" in p:
        pct = Decimal(p["pct"])
        extra = f"{_num(pct, 0 if pct == pct.to_integral() else 1)}%"
    elif "level" in p:
        extra = f"mức {_num(Decimal(p['level']), 2)}"
    elif "n" in p:
        extra = f"ngưỡng {p['n']}"
    else:
        extra = ""
    return f"{KINDS[cond['kind']][0]}{f' ({extra})' if extra else ''}"


def holding(cond: dict, today: date) -> bool:
    """A Giữ tiếp, có lý do in force (until its review date)."""
    return _holding(cond, today)


def _holding(cond: dict, today: date) -> bool:
    hold = cond.get("hold")
    return bool(hold) and (hold.get("until") is None or today < date.fromisoformat(hold["until"]))  # the review is due on its date


def advance(thesis: dict, results: dict[str, dict], *, today: date, price: Decimal | None) -> tuple[dict, list[dict]]:
    """Apply one check. A broken condition stays broken (only its current reading changes) until the thesis closes or the owner
    holds on with a reason. Returns the events to report: first (newly broken, offered until sent), step (a further 5% fall
    from the price at the first report), review (a hold-on date has passed)."""
    t = {**thesis, "conditions": [dict(c) for c in thesis["conditions"]]}
    events = []
    for c in t["conditions"]:
        r = results.get(c["id"])
        if r is None:
            continue
        if c["status"] == "broken":
            c["current"] = r["reading"] or r["reason"]
        else:
            c.update(status=r["state"], reading=r["reading"], reason=r["reason"], current=r["reading"])
            if r["state"] == "broken":
                c.update(broken_on=today.isoformat(), broken_price=None if price is None else format(price.normalize(), "f"),
                         broken_reading=r["reading"])
        if c["status"] != "broken":
            continue
        hold = c.get("hold")
        if _holding(c, today):
            continue
        if hold and not hold.get("review_sent"):
            events.append({"type": "review", "condition": c})
        elif not c["sent_first"]:
            events.append({"type": "first", "condition": c})
        elif price is not None and c["broken_price"]:
            level = int((1 - price / Decimal(c["broken_price"])) / STEP)
            if level >= 1 and level not in c["steps_sent"] and level > max(c["steps_sent"], default=0):
                events.append({"type": "step", "condition": c, "level": level})
    return t, events


def mark_sent(thesis: dict, events: list[dict]) -> dict:
    """Record the events as delivered (call only after the message went out)."""
    t = {**thesis, "conditions": [dict(c) for c in thesis["conditions"]]}
    by_id = {c["id"]: c for c in t["conditions"]}
    for e in events:
        c = by_id.get(e["condition"]["id"])
        if c is None:
            continue
        if e["type"] == "first":
            c["sent_first"] = True
        elif e["type"] == "step":
            c["steps_sent"] = sorted({*c["steps_sent"], e["level"]})
        elif e["type"] == "review":
            c["hold"] = {**c["hold"], "review_sent": True}
            c["sent_first"] = True
    return t


def hold_condition(thesis: dict, cond_id: str, *, reason: str, until: date | None, new_condition: dict | None, today: date, entry_id: str,
                   company: str | None = None, fair: str | None = None) -> dict:
    """Giữ tiếp, có lý do: a written reason and either a replacement condition or a review date within 90 days."""
    c = next((c for c in thesis["conditions"] if c["id"] == cond_id), None)
    if c is None:
        raise ThesisError("condition_not_found", "Không tìm thấy điều kiện này; hãy tải lại.")
    if c["status"] != "broken":
        raise ThesisError("not_broken", "Chỉ điều kiện đã bị phá mới cần quyết định giữ tiếp.")
    if not reason.strip():
        raise ThesisError("reason_required", "Viết lý do giữ tiếp.")
    if new_condition is None and until is None:
        raise ThesisError("hold_needs_condition_or_date", "Đặt điều kiện mới hoặc ngày xem lại.")
    if new_condition is not None and until is not None:
        raise ThesisError("hold_one_way", "Chọn một trong hai: ngày xem lại hoặc điều kiện mới.")
    if until is not None and not today < until <= today + timedelta(days=MAX_HOLD_DAYS):
        raise ThesisError("invalid_review_date", f"Ngày xem lại trong vòng {MAX_HOLD_DAYS} ngày tới.")
    record = {"type": "hold", "condition": c["id"], "kind": c["kind"], "on": today.isoformat(), "reason": reason.strip(),
              "broken_on": c["broken_on"], "broken_price": c["broken_price"], "until": None if until is None else until.isoformat(),
              "entry_id": entry_id}
    t = {**thesis, "history": [*thesis["history"]]}
    if new_condition is not None:
        fresh = _fresh(validate_condition(new_condition, company=company), today, fair)
        t["history"].append({**c, "ended_on": today.isoformat(), "ended_by": "hold"})
        t["conditions"] = [fresh if x["id"] == cond_id else x for x in thesis["conditions"]]
    else:
        t["conditions"] = [{**x, "hold": {"since": today.isoformat(), "until": until.isoformat(), "reason": reason.strip(), "entry_id": entry_id,
                                          "review_sent": False}} if x["id"] == cond_id else x for x in thesis["conditions"]]
    t["history"].append(record)
    return t


def edit_thesis(thesis: dict, raw: dict, *, company: str | None, today: date, fair: str | None) -> dict:
    """Change reasons, note and conditions. A broken condition can be neither changed nor removed (only held on with a reason);
    a changed condition starts afresh under a new id and the old one goes to history."""
    validated = validate_thesis(raw, company=company)
    current = {c["id"]: c for c in thesis["conditions"]}
    kept_ids = [c.get("id") for c in raw["conditions"]]
    history = [*thesis["history"]]
    for c in thesis["conditions"]:
        if c["status"] == "broken" and c["id"] not in kept_ids:
            raise ThesisError("broken_locked", "Điều kiện đã bị phá chỉ thay đổi qua “Giữ tiếp, có lý do”.")
    conditions = []
    for asked, checked in zip(raw["conditions"], validated["conditions"]):
        old = current.get(asked.get("id"))
        if old is not None and old["kind"] == checked["kind"] and old["params"] == checked["params"]:
            conditions.append(old)
            continue
        if old is not None:
            if old["status"] == "broken":
                raise ThesisError("broken_locked", "Điều kiện đã bị phá chỉ thay đổi qua “Giữ tiếp, có lý do”.")
            history.append({**old, "ended_on": today.isoformat(), "ended_by": "edit"})
        conditions.append(_fresh(checked, today, fair))
    history += [{**c, "ended_on": today.isoformat(), "ended_by": "edit"} for c in thesis["conditions"] if c["id"] not in kept_ids]
    history.append({"type": "edit", "on": today.isoformat(), "version": thesis["version"], "reasons": thesis["reasons"], "note": thesis["note"],
                    **({"target": thesis["target"]} if thesis.get("target") else {})})
    old, new = thesis.get("target"), validated.get("target")
    target = None if not new else old if old and (old["return"], old["months"]) == (new["return"], new["months"]) else {**new, "set_on": today.isoformat()}
    return {**thesis, "reasons": validated["reasons"], "note": validated["note"], "target": target, "conditions": conditions, "history": history,
            "version": thesis["version"] + 1}


def validate_thesis(raw: dict, *, company: str | None) -> dict:
    reasons = raw.get("reasons") or []
    if not reasons:
        raise ThesisError("reason_required", "Chọn ít nhất một lý do mua.")
    if any(r not in REASONS for r in reasons):
        raise ThesisError("invalid_reason", "Lý do mua không hợp lệ.")
    note = str(raw.get("note") or "")
    if len(note) > 2000:
        raise ThesisError("invalid_note", "Lời viết tối đa 2.000 ký tự.")
    conditions = raw.get("conditions") or []
    if not conditions:
        raise ThesisError("condition_required", "Đặt ít nhất một điều kiện cho biết bạn đã sai.")
    if len(conditions) > MAX_CONDITIONS:
        raise ThesisError("invalid_condition", f"Tối đa {MAX_CONDITIONS} điều kiện.")
    kept = [validate_condition(c, company=company) for c in conditions]
    if "fomo" in reasons and not any(c["kind"] == "loss_vs_cost" for c in kept):
        raise ThesisError("loss_limit_required", "Mua vì sợ bỏ lỡ thì cần đặt mức lỗ tối đa so với giá vốn.")
    return {"reasons": [r for r in REASONS if r in reasons], "note": note, "conditions": kept, "target": validate_target(raw.get("target"))}
