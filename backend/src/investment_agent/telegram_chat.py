"""Hỏi đáp qua Telegram (owner, 02/01/2027, docs/superpowers/specs/2027-01-02-hoi-dap-telegram-design.md).

Waits for messages to the bot and answers the paired account, in its private chat only, from the app's own pages on this machine (signed
internal API). Keywords and buttons, no AI; reads only. The log keeps errors: never a question, an answer, an account or the token.

    python -m investment_agent.telegram_chat     started by the InvestmentAgent-TelegramChat task at logon
"""

import json
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

import httpx

from investment_agent.api.auth import InternalAuthSettings
from investment_agent.api.warmup import BASE, signed_headers
from investment_agent.notifications.render import MAX_MESSAGE, split_message
from investment_agent.notifications.telegram import TelegramSender
from investment_agent.services import telegram_pairing as pairing
from investment_agent.services.assistant_answers import answer
from investment_agent.services.assistant_cards import MENU, Answer, Buttons, Read
from investment_agent.services.assistant_words import Intent, parse

log = logging.getLogger(__name__)
REPO_ROOT = Path(__file__).resolve().parents[3]
VN = timezone(timedelta(hours=7))
POLL_SECONDS, LATE_AFTER, MAX_WAIT = 50, timedelta(minutes=2), 60
_COMMAND = re.compile(r"/(menu|start)(@\w+)?", re.I)
_BUTTON = re.compile(r"q:(today|portfolio|money_in|theses|report|health|market|macro|gold|war|season)|s:([A-Z0-9]{1,10}):(price|valuation|events|thesis|season)")
HELLO = Answer("Chào bạn, mình trả lời từ phần mềm trên máy bạn.", ["Nhắn một mã đang theo dõi (FPT), \"định giá HPG\", \"cổ tức KDH\", \"vàng\", hoặc bấm một nút."], MENU)
PAIRED = Answer("Đã ghép tài khoản này.", ["Từ giờ mình chỉ trả lời bạn, trong chat riêng này. Nhắn một mã đang theo dõi hoặc bấm một nút."], MENU)
WRONG_CODE = Answer("Mã không đúng.", ["Xem lại mã ở Cài đặt → Hỏi đáp qua Telegram. Nhập sai 5 lần thì phải tạo mã mới."])
PRIVATELY = Answer("Bạn nhắn riêng cho mình nhé.", ["Mình chỉ trả lời trong chat riêng, không trả lời trong nhóm."])
UNREAD_LIST = Answer("Chưa đọc được danh sách mã", ["Phần mềm trên máy chưa trả lời. Thử lại sau ít phút, hoặc bấm một nút."], MENU)
FAILED = Answer("Có lỗi khi trả lời câu này", ["Lỗi đã ghi vào logs/telegram-chat.log trên máy."])


class ChatError(Exception):
    """Telegram did not give the new messages; the text never holds the token."""


class Bot:
    def __init__(self, token: str, client: httpx.Client):
        self._url, self._client, self._sender = f"https://api.telegram.org/bot{token}/", client, TelegramSender(token, client=client)

    def _call(self, method: str, body: dict, timeout: float = 20) -> dict:
        try:
            response = self._client.post(self._url + method, json=body, timeout=httpx.Timeout(timeout, connect=10))
            data = response.json() if response.status_code == 200 else {}
        except (httpx.HTTPError, ValueError) as exc:
            raise ChatError(type(exc).__name__) from None  # the original names the address, and so the token
        if not data.get("ok"):
            raise ChatError(f"http_{response.status_code}")
        return data

    def _try(self, method: str, body: dict) -> None:
        try:
            self._call(method, body)
        except ChatError:
            pass

    def updates(self, offset: int | None) -> list[dict]:
        """New messages, waiting up to POLL_SECONDS; asking from an offset tells Telegram the earlier ones are done."""
        body = {"timeout": POLL_SECONDS, "allowed_updates": ["message", "callback_query"]}
        return self._call("getUpdates", body if offset is None else {**body, "offset": offset}, POLL_SECONDS + 15)["result"]

    def send(self, chat_id: int, text: str, buttons: Buttons | None = None) -> None:
        keyboard = {"inline_keyboard": [[{"text": label, "callback_data": data} for label, data in row] for row in buttons]} if buttons else None
        outcome = self._sender.send(chat_id, text, keyboard)
        if outcome.status != "sent":
            log.warning("answer not delivered: %s %s", outcome.status, outcome.error)

    def typing(self, chat_id: int) -> None:
        self._try("sendChatAction", {"chat_id": chat_id, "action": "typing"})

    def ack(self, callback_id: str) -> None:
        self._try("answerCallbackQuery", {"callback_query_id": callback_id})

    def name_commands(self) -> None:
        self._try("setMyCommands", {"commands": [{"command": "menu", "description": "Các câu hỏi nhanh"}], "scope": {"type": "all_private_chats"}})


def reader(settings: InternalAuthSettings, client: httpx.Client, *, clock: Callable[[], float] = time.time, base: str = BASE) -> Read:
    def read(path: str, body: dict | None = None) -> dict | None:
        target, method = f"/internal/{path}", "GET" if body is None else "POST"
        content = b"" if body is None else json.dumps(body).encode()
        headers = {**signed_headers(settings, method, target, now=clock(), body=content), "content-type": "application/json"}
        try:
            response = client.request(method, base + target, content=content, headers=headers)
            return response.json() if response.status_code == 200 else None
        except (httpx.HTTPError, ValueError):
            return None
    return read


def _send(bot, chat_id: int, a: Answer, note: str = "") -> None:
    if a.parts is not None:
        parts = [*([note] if note else []), *a.parts]
    else:
        text = "\n".join([*([note] if note else []), a.title, *a.lines])
        parts = [text] if len(text) <= MAX_MESSAGE else split_message(text)
    for i, part in enumerate(parts, 1):
        bot.send(chat_id, part, a.buttons if i == len(parts) else None)


def _ask(text: str, read: Read) -> Answer:
    if _COMMAND.fullmatch(text.strip()) or text.strip().lower() == "menu":
        return HELLO
    watched = read("watchlist")
    intent = parse(text, [r["ticker"] for r in watched["rows"]] if watched else [])
    return UNREAD_LIST if watched is None and intent.kind == "unknown" else answer(intent, read)


def _reply(bot, chat_id: int, make: Callable[[], Answer], note: str = "") -> None:
    bot.typing(chat_id)
    try:
        a = make()
    except Exception as exc:  # noqa: BLE001 - said to the owner; the log names the place only, a message could hold a figure
        last = exc.__traceback__
        while last.tb_next:
            last = last.tb_next
        log.error("answer failed: %s at %s:%s", type(exc).__name__, Path(last.tb_frame.f_code.co_filename).name, last.tb_lineno)
        a = FAILED
    _send(bot, chat_id, a, note)


def handle(update: dict, *, bot, read: Read, data_dir, now: datetime) -> None:
    owner = pairing.owner_id(data_dir)
    if pressed := update.get("callback_query"):
        chat, button = (pressed.get("message") or {}).get("chat") or {}, _BUTTON.fullmatch(pressed.get("data") or "")
        if owner is None or pressed["from"]["id"] != owner or chat.get("type") != "private" or not button:
            return
        bot.ack(pressed["id"])
        question, symbol, focus = button.groups()
        _reply(bot, chat["id"], lambda: answer(Intent(question) if question else Intent("stock", symbol, focus), read))
        return
    message = update.get("message") or {}
    sender, chat, text = (message.get("from") or {}).get("id"), message.get("chat") or {}, message.get("text") or ""
    if sender is None:
        return
    if chat.get("type") != "private":
        if sender == owner and _COMMAND.fullmatch(text.strip()):
            _send(bot, chat["id"], PRIVATELY)
        return
    paired = pairing.try_code(data_dir, text, sender, now=now)
    if paired is not None:
        _send(bot, chat["id"], PAIRED if paired else WRONG_CODE)
    elif sender == owner:
        asked = datetime.fromtimestamp(message["date"], VN)
        _reply(bot, chat["id"], lambda: _ask(text, read),
               f"Trả lời muộn: bạn hỏi lúc {asked:%H:%M} ngày {asked:%d/%m}." if now - asked > LATE_AFTER else "")


def listen(bot, *, read: Read, data_dir, clock: Callable[[], datetime], sleep: Callable[[float], None] = time.sleep) -> None:
    """Until stopped. Each message is taken once: one that raises is logged and passed over."""
    offset, wait, trouble = None, 5, None
    while True:
        try:
            updates = bot.updates(offset)
            pairing.beat(data_dir, now=clock())
        except (ChatError, OSError) as exc:
            if str(exc) != trouble:  # once per kind: an evening without the Internet is one line
                trouble = str(exc)
                log.warning("no messages from Telegram: %s", trouble)
            sleep(wait)
            wait = min(wait * 2, MAX_WAIT)
            continue
        wait, trouble = 5, None
        for update in updates:
            offset = update["update_id"] + 1
            try:
                handle(update, bot=bot, read=read, data_dir=data_dir, now=clock())
            except Exception as exc:  # noqa: BLE001 - the next message must still be answered
                log.error("message passed over: %s", type(exc).__name__)


def configure_logging(path: Path, token: str) -> None:
    from investment_agent.security.redaction import RedactingFilter
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    handler.setLevel(logging.WARNING)
    handler.addFilter(RedactingFilter([token]))
    logging.getLogger().addHandler(handler)


def main() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Chưa có TELEGRAM_BOT_TOKEN trong .env.local.")
        return 1
    configure_logging(REPO_ROOT / "logs" / "telegram-chat.log", token)
    data_dir = Path(os.environ.get("INVESTMENT_DATA_DIR") or REPO_ROOT / "data")
    with httpx.Client() as telegram, httpx.Client(timeout=60) as pages:
        bot = Bot(token, telegram)
        bot.name_commands()
        listen(bot, read=reader(InternalAuthSettings.from_env(), pages), data_dir=data_dir, clock=lambda: datetime.now(timezone.utc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
