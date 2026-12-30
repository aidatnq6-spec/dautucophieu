"""Nhắc nhiều quy tắc xấu riêng (spec 2026-12-27-quy-tac-ro-design.md): one Telegram note when a held ticker comes to MANY_OWN worse rules of its
own after QUIET evenings under that. Read from the boards kept each evening (data/clear-rules); nothing is told
before QUIET earlier ones are kept (a rehearsal on 27/12/2026 with one earlier board told eleven tickers in an evening). A note Telegram did not take is tried again while
the ticker is still there. The state is kept in data/alerts/own-rules.json."""

import json
import os
from collections.abc import Callable
from itertools import islice
from pathlib import Path

from investment_agent.market.clear_rules import MANY_OWN, clear_rules, kept_boards, own_worse
from investment_agent.notifications.render import MAX_MESSAGE

STATE = "own-rules.json"
QUIET = 20
FEW_CLEAR = 1  # a note with no more rules than this still clear in the later period says it rests on weakened ones (owner, 30/12/2026)


def check_own_rules(data_dir: Path, *, held: set[str], checks: dict | None, send: Callable[[str], bool]) -> dict:
    path = Path(data_dir) / "alerts" / STATE
    state = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"session": None, "waiting": []}
    boards, rules = list(islice(kept_boards(data_dir), QUIET + 1)), clear_rules(checks)
    if not boards or not rules:
        return {"status": "nothing", "new": 0, "sent": False}
    now, earlier = boards[0], boards[1:]
    if state["session"] == now["date"] and not state["waiting"]:
        return {"status": "kept", "new": 0, "sent": False}
    many = {s: ids for s, ids in own_worse(now["rows"], rules).items() if s in held and len(ids) >= MANY_OWN}
    before = [(set(b["rows"]) - set(b["no_candles"]), own_worse(b["rows"], rules)) for b in earlier]  # without candles the count is too low to compare

    def arrived(symbol: str) -> bool:
        counts = [len(own[symbol]) for told, own in before if symbol in told]
        return bool(counts) and max(counts) < MANY_OWN
    enough = len(earlier) >= QUIET
    new = {} if state["session"] == now["date"] or not enough else {s: ids for s, ids in many.items() if arrived(s)}
    new |= {s: many[s] for s in state["waiting"] if s in many}
    sent = bool(new) and bool(send(_text(now["date"], new, rules)))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"session": now["date"], "waiting": [] if sent else sorted(new)}), encoding="utf-8")
    os.replace(tmp, path)
    return {"status": "ok" if enough else "baseline", "new": len(new), "sent": sent}


def _faded(rule: dict) -> str | None:
    """"không còn rõ từ 7/2021", for a rule that is no longer clear in the later period of Kiểm chứng quy tắc kỹ thuật."""
    day = rule["faded_from"]
    return f"không còn rõ từ {int(day[5:7])}/{day[:4]}" if day else None


def _weakened(ids: list[str], weak: dict[str, str]) -> str:
    old = [i for i in ids if i in weak]
    if not old:
        return ""
    return f", {len(old)} {weak[old[0]]}" + (". Phần lớn dựa vào quy tắc đã yếu." if len(ids) - len(old) <= FEW_CLEAR else "")


def _text(day: str, new: dict[str, list[str]], rules: dict[str, dict]) -> str:
    head = f"📉 Mã đang nắm có từ {MANY_OWN} quy tắc xấu riêng (phiên {'/'.join(reversed(day.split('-')))})"
    foot = ["Đã đo: mã vừa chạm mức này kém các mã cùng xu hướng, cùng đà giá khoảng 0,7 điểm % sau 20 phiên, 1,3 điểm % sau 60 phiên; chỉ tính trước 7/2021 thì chưa rõ. "
            "Quy tắc được chọn trên chính dữ liệu đó nên thực tế có thể nhẹ hơn. Đây là lời nhắc xem lại, không phải lệnh bán.",
            "Xem Xu hướng → Mã theo dõi theo các quy tắc có kết quả rõ."]
    weak = {i: said for ids in new.values() for i in ids if (said := _faded(rules[i]))}
    if weak:
        said = next(iter(weak.values()))
        foot.insert(1, f"“{said[0].upper()}{said[1:]}”: chỉ tính từ đó thì chưa thấy khác ngày thường rõ rệt; phần lớn vẫn cùng chiều nhưng nhẹ hơn.")
    counts = [f"• {symbol}: {len(ids)} quy tắc" + _weakened(ids, weak) for symbol, ids in sorted(new.items())]
    named = [line for count, (_, ids) in zip(counts, sorted(new.items())) for line in (count, *(f"   – {rules[i]['text']}" + (f" ({weak[i]})" if i in weak else "") for i in ids))]
    whole = "\n".join([head, *named, *foot])
    return whole if len(whole.encode("utf-16-le")) // 2 <= MAX_MESSAGE else "\n".join([head, *counts, *foot])  # Telegram counts UTF-16 units
