"""Nhắc chiến sự (spec 2027-01-02-nhac-chien-su-design.md): a Telegram note once two papers carry the same kind of event. Nothing is sent from
22:00 to 06:00; what was seen then goes out as one note from 06:00. An event is queued when seen and leaves the queue only once Telegram took
it, so the night, the daily limit and a failed send all wait in the same place. State in data/alerts/war-news.json; public headlines only."""

import json
import os
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

from investment_agent.brief.news import VN
from investment_agent.market.war_board import keep_headlines
from investment_agent.market.war_news import FEEDS, KINDS, fetch_war_news

STATE = "war-news.json"
LOOK_BACK, TOGETHER, SAME_EVENT = timedelta(hours=12), timedelta(hours=6), timedelta(hours=6)
NIGHT_FROM, NIGHT_TO = 22, 6
MAX_A_DAY = 6
MIN_PAPERS = 2
FOOTER = "Lọc theo từ khóa trong tiêu đề báo; các báo có thể cùng dẫn một hãng tin. Không phải khuyến nghị mua bán."


def at_night(at: datetime) -> bool:
    return at.hour >= NIGHT_FROM or at.hour < NIGHT_TO


def _event(items: list[dict], kind: str, *, since: datetime, now: datetime) -> dict | None:
    """The kind's first headline from each paper, once two papers carry it within TOGETHER of each other."""
    rows = sorted(((datetime.fromisoformat(i["published"]), i) for i in items if kind in i["kinds"]), key=lambda r: r[0])
    rows = [r for r in rows if since < r[0] <= now + timedelta(minutes=10)]
    for start, _ in rows:
        first: dict[str, dict] = {}
        for at, item in rows:
            if start <= at <= start + TOGETHER:
                first.setdefault(item["source"], item)
        if len(first) >= MIN_PAPERS:
            return {"kind": kind, "seen": now.isoformat(), "items": [{k: i[k] for k in ("title", "url", "source", "published")} for i in first.values()]}
    return None


def _text(queue: list[dict], unread: list[str]) -> str:
    gathered = any(at_night(datetime.fromisoformat(e["seen"])) for e in queue)
    lines = ["⚠️ Chiến sự Trung Đông" + (" (gom tin đêm đến 06:00)" if gathered else "")]
    for event in queue:
        lines.append(f"\n• {KINDS[event['kind']]} ({len(event['items'])} báo)")
        for i in event["items"]:
            lines += [f"{datetime.fromisoformat(i['published']).astimezone(VN).strftime('%H:%M %d/%m')} {i['source']}: {i['title']}", i["url"]]
    lines.append("")
    if unread:
        lines.append(f"Không đọc được: {', '.join(unread)}.")
    return "\n".join([*lines, FOOTER])


def check_war_news(data_dir: Path, *, get: Callable[[str], str], send: Callable[[str], bool | None], now: datetime) -> dict:
    """send answers True (taken), False (try again next run) or None (scheduled delivery is off: nothing is kept for later)."""
    now = now.astimezone(VN)
    path = Path(data_dir) / "alerts" / STATE
    state = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"told": {}, "queue": [], "day": None, "sent": 0}
    if state["day"] != now.date().isoformat():
        state |= {"day": now.date().isoformat(), "sent": 0}
    items, unread = fetch_war_news(get)
    keep_headlines(data_dir, items, unread, now=now)  # khối Chiến sự ở Vĩ mô
    new = 0
    for kind in KINDS:
        told = state["told"].get(kind)
        since = max(now - LOOK_BACK, datetime.fromisoformat(told) + SAME_EVENT) if told else now - LOOK_BACK
        if event := _event(items, kind, since=since, now=now):
            state["queue"].append(event)
            state["told"][kind] = now.isoformat()
            new += 1
    sent = False
    if state["queue"] and not at_night(now) and state["sent"] < MAX_A_DAY:
        taken = send(_text(state["queue"], unread))
        sent = taken is True
        if sent or taken is None:
            state["queue"] = []
        state["sent"] += sent
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return {"status": "ok" if len(FEEDS) - len(unread) >= MIN_PAPERS else "failed", "new": new, "sent": sent, "waiting": len(state["queue"]), "unread": unread}
