"""Dò lịch giao dịch HOSE: each run reads HOSE's latest news (api.hsx.vn, robots.txt allows) and tells over Telegram, once, a notice whose
title speaks of days off or the trading calendar of this year (and of next year from 1 December), with its link: to make the calendar
file when it is missing, or to check it when it exists. Until 27/11/2026 the watch stopped once a year's file existed, and so missed
HOSE's notice of 11/11/2026 adding 24/11/2026 (Ngày Văn hóa Việt Nam). The calendar file is edited by hand; nothing is guessed here.
A run that cannot read the list keeps the reason and the first such day; from the second day on the health check says so
(26/12/2026: HOSE refused the list's first page and the step went on ending in exit 0 without a word)."""

import json
import os
import re
from datetime import date, datetime
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

from investment_agent.market.providers.hose_data import news_url

LINK = "https://www.hsx.vn/tin-tuc/tin-hose/chi-tiet/{id}"
STATE = ("alerts", "calendar-watch.json")
VN = ZoneInfo("Asia/Ho_Chi_Minh")
UNREAD_DAYS = 2  # a passing outage of a day is not told
_WORDS = re.compile(r"nghỉ|lịch giao dịch|ngày lễ", re.IGNORECASE)


def default_get(url: str) -> str:
    import httpx
    response = httpx.get(url, timeout=90, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
    response.raise_for_status()
    return response.text


class _Unread(Exception):
    pass


def _items(get: Callable[[str], str], today: date) -> list[dict]:
    """HOSE's latest notices; _Unread with the reason in words when the list cannot be read."""
    try:
        text = get(news_url(today))
    except Exception as error:
        name = type(error).__name__
        raise _Unread("HOSE không trả lời kịp" if "Timeout" in name else f"không đọc được ({name})") from error
    if "Request Rejected" in text:
        raise _Unread("HOSE từ chối trang danh sách tin (Request Rejected)")
    try:
        return json.loads(text)["data"]["list"] or []
    except (ValueError, KeyError, TypeError) as error:
        raise _Unread("HOSE trả về nội dung không phải danh sách tin") from error


def watching(today: date) -> list[int]:
    return [today.year] + ([today.year + 1] if today.month == 12 else [])


def looking_for(config_dir: Path, today: date) -> list[int]:
    """The years watched whose calendar file is still missing."""
    return [y for y in watching(today) if not (Path(config_dir) / f"trading-calendar-hose-{y}.json").is_file()]


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _state(data_dir: Path) -> dict:
    path = Path(data_dir).joinpath(*STATE)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"told": []}


def unread_problem(data_dir: Path, *, today: date) -> dict | None:
    """For the health check: HOSE's news unread for UNREAD_DAYS days, so a new day off may be missed."""
    unread = _state(data_dir).get("unread")
    if not unread or (today - (since := date.fromisoformat(unread["since"]))).days < UNREAD_DAYS:
        return None
    return {"id": "source:calendar-watch", "label": "Dò lịch giao dịch HOSE",
            "detail": f"không đọc được tin HOSE từ {since.strftime('%d/%m/%Y')}: {unread['reason']}; "
                      "thông báo nghỉ giao dịch mới có thể bị sót, xem tay ở https://www.hsx.vn"}


def watch_calendar(data_dir: Path, config_dir: Path, *, get: Callable[[str], str] = default_get, send: Callable[[str], bool],
                   today: date) -> dict:
    years, missing = watching(today), looking_for(config_dir, today)
    path = Path(data_dir).joinpath(*STATE)
    state = _state(data_dir)
    try:
        items = _items(get, today)
    except _Unread as error:
        since = (state.get("unread") or {}).get("since") or today.isoformat()
        _write(path, {**state, "unread": {"since": since, "reason": str(error)}})
        return {"status": "source_error", "reason": str(error), "watching": years, "looking_for": missing, "sent": 0}
    if state.pop("unread", None):
        _write(path, state)
    sent = 0
    for item in items:
        title = (item.get("title") or "").strip()
        year = next((y for y in years if str(y) in title), None)
        if year is None or not _WORDS.search(title) or item["id"] in state["told"]:
            continue
        day = datetime.fromtimestamp(item["postedDate"], VN).strftime("%d/%m/%Y")
        head = f"Lịch giao dịch HOSE {year}: HOSE vừa đăng “{title}” ({day}) {LINK.format(id=item['id'])}\n"
        text = head + (f"Phần mềm chưa có tệp config/trading-calendar-hose-{year}.json: gửi thông báo này để tạo lịch theo đúng số ngày nghỉ HOSE công bố."
                       if year in missing else
                       f"Kiểm lại config/trading-calendar-hose-{year}.json: thông báo này có thể thêm hoặc đổi ngày nghỉ của năm đang dùng.")
        if send(text):
            state["told"].append(item["id"])
            _write(path, state)
            sent += 1
    return {"status": "ok", "watching": years, "looking_for": missing, "sent": sent}
