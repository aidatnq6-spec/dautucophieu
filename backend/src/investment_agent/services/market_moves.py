"""Nhắc khi giá dầu, vàng biến động mạnh (spec 2027-01-02-nhac-chien-su-design.md, bước 3): Brent 5% against the last price of the day before, gold
3% against 24 hours before (the owner's choice, 02/01/2027, from how often each happened). Told once a direction for a New York day (oil) or 24
hours (gold), again at each further whole threshold. A move waits in the queue through the night and until Telegram took it. Public prices only."""

import json
import os
from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from investment_agent.brief.news import VN
from investment_agent.market.leading import OILPRICE_PAGE, MacroStore, oilprice_quote
from investment_agent.market.macro_board import STATS, _dec
from investment_agent.market.war_board import recent_headlines
from investment_agent.services.war_alerts import at_night

STATE = "market-moves.json"
NEW_YORK = ZoneInfo("America/New_York")
LABEL = {"brent": ("Dầu Brent", "USD/thùng"), "gold": ("Vàng thế giới", "USD/oz")}
THRESHOLD = {"brent": Decimal("0.05"), "gold": Decimal("0.03")}
OIL_EVERY = timedelta(minutes=14)  # every third five-minute run, whichever second it starts at
OIL_CLOSED, REFERENCE_DAYS, AGAIN = timedelta(hours=6), 5, timedelta(hours=24)
SILENT = timedelta(hours=2)
NEWS_BEFORE, NEWS_MAX = timedelta(hours=6), 3


def _number(v: Decimal | str, digits: int | None = None) -> str:
    d = Decimal(v)
    text = f"{d:,.{digits}f}" if digits is not None else f"{d.normalize():,f}"
    return text.replace(",", " ").replace(".", ",").replace(" ", ".")


def _oil(state: dict, data_dir: Path, page: str, now: datetime) -> dict | None:
    """Brent against the last price of an earlier New York day: the one this step read, or the macro store's when it is from a later day."""
    at, price = oilprice_quote(page, blend="Brent-Crude")
    day = at.astimezone(NEW_YORK).date()
    earlier = {o["date"]: o["value"] for o in MacroStore(data_dir).read("brent")} | state["oil_days"]
    state["oil_days"] = dict(sorted((state["oil_days"] | {day.isoformat(): str(price)}).items())[-10:])
    before = max((d for d in earlier if d < day.isoformat()), default=None)
    if now - at > OIL_CLOSED or before is None or (day - date.fromisoformat(before)).days > REFERENCE_DAYS:
        return None
    return {"price": price, "ref": Decimal(earlier[before]), "ref_text": f"{_number(earlier[before])} ({before[8:10]}/{before[5:7]})", "window": day.isoformat()}


def _gold(text: str) -> dict:
    stats = json.loads(text)
    last, opened = _dec(stats.get("last")), _dec(stats.get("open"))
    if not last or not opened or last <= 0 or opened <= 0:
        raise ValueError("gold_unreadable")
    return {"price": last, "ref": opened, "ref_text": f"{_number(opened)} (24 giờ trước)", "window": None}


def _crossed(state: dict, asset: str, quote: dict, now: datetime) -> dict | None:
    change = quote["price"] / quote["ref"] - 1
    steps, way = int(abs(change) / THRESHOLD[asset]), "up" if change > 0 else "down"
    if steps == 0:
        return None
    told = state["told"].get(f"{asset}:{way}")
    same = told and (told["window"] == quote["window"] if quote["window"] else now - datetime.fromisoformat(told["since"]) < AGAIN)
    if same and steps <= told["steps"]:
        return None
    state["told"][f"{asset}:{way}"] = {"window": quote["window"], "since": told["since"] if same else now.isoformat(), "steps": steps}
    return {"asset": asset, "way": way, "change": str(abs(change)), "price": str(quote["price"]), "ref_text": quote["ref_text"], "seen": now.isoformat()}


def _text(queue: list[dict], latest: dict, news: list[dict], now: datetime) -> str:
    gathered = any(at_night(datetime.fromisoformat(e["seen"])) for e in queue)
    lines = ["📊 Giá biến động mạnh" + (" (gom tin đêm đến 06:00)" if gathered else "")]
    for e in queue:
        (label, unit), seen = LABEL[e["asset"]], datetime.fromisoformat(e["seen"]).astimezone(VN)
        lines += [f"• {label} {'tăng' if e['way'] == 'up' else 'giảm'} {_number(Decimal(e['change']) * 100, 1)}%",
                  f"  {_number(e['price'])} {unit} lúc {seen.strftime('%H:%M %d/%m')}, so với {e['ref_text']}"]
        if now - seen >= timedelta(minutes=15) and e["asset"] in latest:
            lines.append(f"  Lúc gửi: {_number(latest[e['asset']])} {unit}")
    if news:
        lines += ["", "Tin chiến sự trong 6 giờ trước đó (không khẳng định là nguyên nhân):"]
        for h in news:
            lines += [f"{datetime.fromisoformat(h['published']).astimezone(VN).strftime('%H:%M %d/%m')} {h['source']}: {h['title']}", h["url"]]
    return "\n".join([*lines, "", "Brent theo OilPrice, chậm khoảng 10 phút; vàng theo PAXG trên Coinbase. Không phải khuyến nghị mua bán."])


def check_market_moves(data_dir: Path, *, get: Callable[[str], str], send: Callable[[str], bool | None], now: datetime) -> dict:
    """send answers True (taken), False (try again next run) or None (scheduled delivery is off: nothing is kept for later)."""
    data_dir, now = Path(data_dir), now.astimezone(VN)
    path = data_dir / "alerts" / STATE
    state = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {
        "told": {}, "queue": [], "oil_days": {}, "oil_asked": None, "latest": {}, "answered": {}}
    unread, new = [], 0

    def read(asset: str, quote: Callable[[], dict | None]) -> None:
        nonlocal new
        state["answered"].setdefault(asset, now.isoformat())
        try:
            q = quote()
        except Exception:  # noqa: BLE001 - one source down must not stop the other; named in the log, a failure after SILENT
            unread.append(asset)
            return
        state["answered"][asset] = now.isoformat()
        if q is None:
            return
        state["latest"][asset] = str(q["price"])
        if event := _crossed(state, asset, q, now):
            state["queue"] = [e for e in state["queue"] if (e["asset"], e["way"]) != (asset, event["way"])] + [event]
            new += 1
    if state["oil_asked"] is None or now - datetime.fromisoformat(state["oil_asked"]) >= OIL_EVERY:
        state["oil_asked"] = now.isoformat()
        read("brent", lambda: _oil(state, data_dir, get(OILPRICE_PAGE), now))
    read("gold", lambda: _gold(get(STATS.format(product="PAXG-USD"))))
    sent = False
    if state["queue"] and not at_night(now):
        first = min(datetime.fromisoformat(e["seen"]) for e in state["queue"])
        taken = send(_text(state["queue"], state["latest"], recent_headlines(data_dir, since=first - NEWS_BEFORE, until=now, limit=NEWS_MAX), now))
        sent = taken is True
        if sent or taken is None:
            state["queue"] = []
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    silent = any(now - datetime.fromisoformat(at) > SILENT for at in state["answered"].values())
    return {"status": "failed" if silent else "ok", "new": new, "sent": sent, "waiting": len(state["queue"]), "unread": unread}
