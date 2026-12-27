"""Nhắc nhiều quy tắc xấu riêng (spec 2026-12-27-quy-tac-ro-design.md): one Telegram note when a held ticker comes to MANY_OWN worse rules of its
own after QUIET evenings under that. Read from the boards kept each evening (data/clear-rules). A note Telegram did not take is tried again while
the ticker is still there. The state is kept in data/alerts/own-rules.json."""

import json
import os
from collections.abc import Callable
from itertools import islice
from pathlib import Path

from investment_agent.market.clear_rules import MANY_OWN, clear_rules, kept_boards, own_worse

STATE = "own-rules.json"
QUIET = 20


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
    new = {} if state["session"] == now["date"] else {s: ids for s, ids in many.items() if arrived(s)}
    new |= {s: many[s] for s in state["waiting"] if s in many}
    sent = bool(new) and bool(send(_text(now["date"], new, rules)))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"session": now["date"], "waiting": [] if sent else sorted(new)}), encoding="utf-8")
    os.replace(tmp, path)
    return {"status": "ok" if earlier else "baseline", "new": len(new), "sent": sent}


def _text(day: str, new: dict[str, list[str]], rules: dict[str, dict]) -> str:
    lines = [f"📉 Mã đang nắm có từ {MANY_OWN} quy tắc xấu riêng (phiên {'/'.join(reversed(day.split('-')))})"]
    for symbol, ids in sorted(new.items()):
        lines += [f"• {symbol}: {len(ids)} quy tắc", *(f"   – {rules[i]['text']}" for i in ids)]
    return "\n".join([*lines, "Đã đo: mã ở mức này sau 20 phiên kém các mã khác khoảng 1 điểm %, nhưng riêng lúc vừa chạm mức thì chưa thấy báo trước giá. Đây là lời nhắc xem lại, không phải lệnh bán.",
                       "Xem Xu hướng → Mã theo dõi theo các quy tắc có kết quả rõ."])
