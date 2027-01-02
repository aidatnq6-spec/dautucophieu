"""Hỏi đáp qua Telegram (owner, 02/01/2027, docs/superpowers/specs/2027-01-02-hoi-dap-telegram-design.md).

Waits for messages to the bot and answers the paired account, in its private chat or in a group of only that account and the bot, from the app's own pages on this machine (signed
internal API). Keywords and buttons, no AI; a voice message becomes words on this machine (services.speech). Reads only. The log keeps errors: never a question, an answer, an account or the token.

    python -m investment_agent.telegram_chat     started by the InvestmentAgent-TelegramChat task at logon
"""

import base64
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
from investment_agent.services import telegram_questions as questions
from investment_agent.services.assistant_answers import answer
from investment_agent.services.assistant_cards import MENU, Answer, Buttons, Read, keyboard
from investment_agent.services.assistant_words import Intent, parse

log = logging.getLogger(__name__)
REPO_ROOT = Path(__file__).resolve().parents[3]
VN = timezone(timedelta(hours=7))
POLL_SECONDS, LATE_AFTER, MAX_WAIT = 50, timedelta(minutes=2), 60
MAX_VOICE, MAX_VOICE_BYTES = 30, 700_000
_COMMAND = re.compile(r"/(menu|start)(@\w+)?", re.I)
_BUTTON = re.compile(r"q:(menu|today|portfolio|money_in|theses|report|health|market|macro|gold|war|margin|season)|s:([A-Z0-9]{1,10}):(price|valuation|events|thesis|season)")
HELLO = Answer("Chào bạn, mình trả lời từ phần mềm trên máy bạn.", ["Nhắn một mã đang theo dõi (FPT), \"định giá HPG\", \"cổ tức KDH\", \"vàng\", hoặc bấm một nút."], MENU)
PAIRED = Answer("Đã ghép tài khoản này.", ["Từ giờ mình chỉ trả lời bạn, trong chat riêng hoặc trong nhóm chỉ có bạn và bot. Nhắn một mã đang theo dõi hoặc bấm một nút."], MENU)
WRONG_CODE = Answer("Mã không đúng.", ["Xem lại mã ở Cài đặt → Hỏi đáp qua Telegram. Nhập sai 5 lần thì phải tạo mã mới."])
PRIVATELY = Answer("Bạn nhắn riêng cho mình nhé.", ["Mình chỉ đưa số trong chat riêng hoặc trong nhóm chỉ có bạn và bot. Nhóm này có người khác, hoặc mình chưa kiểm tra được số thành viên."])
NOT_PAIRED = Answer("Chưa ghép tài khoản nào.", ["Trên máy, vào Cài đặt → Hỏi đáp qua Telegram → Tạo mã ghép, rồi nhắn mã đó vào đây."])
UNREAD_LIST = Answer("Chưa đọc được danh sách mã", ["Phần mềm trên máy chưa trả lời. Thử lại sau ít phút, hoặc bấm một nút."], MENU)
TOO_LONG = Answer(f"Tin thoại dài quá {MAX_VOICE} giây", ["Mình chỉ nghe tin thoại ngắn. Nói lại gọn hơn, hoặc gõ chữ."])
NOT_HEARD = Answer("Chưa nghe được tin thoại này", ["Bộ nghe trên máy không chạy, hoặc card đồ họa đang bận. Gõ chữ, hoặc thử lại sau ít phút."], MENU)
SILENT = Answer("Mình không nghe thấy tiếng nói nào", ["Nói lại gần micro hơn, hoặc gõ chữ."])
FAILED = Answer("Có lỗi khi trả lời câu này", ["Lỗi đã ghi vào logs/telegram-chat.log trên máy."])


class ChatError(Exception):
    """Telegram did not give the new messages; the text never holds the token."""


class Bot:
    def __init__(self, token: str, client: httpx.Client):
        self._files = f"https://api.telegram.org/file/bot{token}/"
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
        outcome = self._sender.send(chat_id, text, keyboard(buttons) if buttons else None)
        if outcome.status != "sent":
            log.warning("answer not delivered: %s %s", outcome.status, outcome.error)

    def typing(self, chat_id: int) -> None:
        self._try("sendChatAction", {"chat_id": chat_id, "action": "typing"})

    def ack(self, callback_id: str) -> None:
        self._try("answerCallbackQuery", {"callback_query_id": callback_id})

    def members(self, chat_id: int) -> int:
        """How many are in a group, the bot among them."""
        return self._call("getChatMemberCount", {"chat_id": chat_id})["result"]

    def voice(self, file_id: str) -> bytes:
        """A voice message's sound, in memory only."""
        path = self._call("getFile", {"file_id": file_id})["result"].get("file_path")
        try:
            response = self._client.get(self._files + path, timeout=20) if path else None
        except httpx.HTTPError as exc:
            raise ChatError(type(exc).__name__) from None  # the original names the address, and so the token
        if response is None or response.status_code != 200 or len(response.content) > MAX_VOICE_BYTES:
            raise ChatError("voice_not_read")
        return response.content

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


def _ask(text: str, read: Read, *, data_dir, chat_id: int, now: datetime) -> Answer:
    if _COMMAND.fullmatch(text.strip()) or text.strip().lower() == "menu":
        return HELLO
    watched = read("watchlist")
    intent = parse(text, [r["ticker"] for r in watched["rows"]] if watched else [])
    if intent.kind != "unknown":
        return answer(intent, read)
    if kind := questions.taught(data_dir, text):
        return answer(Intent(kind), read)
    if watched is None:  # perhaps a ticker: not a question to teach
        return UNREAD_LIST
    questions.keep(data_dir, text, chat_id=chat_id, now=now)
    return answer(intent, read)


def _hear(voice: dict, bot, read: Read) -> tuple[str, Answer | None]:
    """A voice message as typed words, or what to say when there are none to answer."""
    if voice.get("duration", 0) > MAX_VOICE:
        return "", TOO_LONG
    try:
        heard = read("speech", {"audio": base64.b64encode(bot.voice(voice["file_id"])).decode()})
    except ChatError as exc:
        log.warning("voice message not read: %s", exc)
        heard = None
    if heard is None:
        return "", NOT_HEARD
    if options := heard["choices"]:
        row = [(o["symbol"], f"s:{o['symbol']}:{parse(o['text'], [o['symbol']]).focus or 'price'}") for o in options]
        return heard["text"], Answer("Bạn hỏi mã nào?", ["Mình chưa nghe rõ tên mã. Bấm mã đúng, hoặc gõ chữ nếu không có ở đây."], [row[i:i + 3] for i in range(0, len(row), 3)])
    return heard["text"], None if heard["text"] else SILENT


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


def _alone(bot, chat: dict) -> bool:
    """The private chat, or a group of only the account and the bot; a count Telegram does not give is not taken for two."""
    if chat.get("type") == "private":
        return True
    try:
        return chat.get("type") in ("group", "supergroup") and bot.members(chat["id"]) == 2
    except ChatError:
        return False


def _pressed(press: dict, *, bot, read: Read, owner: int | None) -> None:
    chat, button = (press.get("message") or {}).get("chat") or {}, _BUTTON.fullmatch(press.get("data") or "")
    if owner is None or press["from"]["id"] != owner or not button or "id" not in chat:
        return
    bot.ack(press["id"])
    question, symbol, focus = button.groups()
    if not _alone(bot, chat):
        _send(bot, chat["id"], PRIVATELY)
    elif question == "menu":
        _send(bot, chat["id"], HELLO)
    else:
        _reply(bot, chat["id"], lambda: answer(Intent(question) if question else Intent("stock", symbol, focus), read))


def handle(update: dict, *, bot, read: Read, data_dir, now: datetime) -> None:
    owner = pairing.owner_id(data_dir)
    if press := update.get("callback_query"):
        return _pressed(press, bot=bot, read=read, owner=owner)
    message = update.get("message") or {}
    sender, chat, text = (message.get("from") or {}).get("id"), message.get("chat") or {}, message.get("text") or ""
    command, code = bool(_COMMAND.fullmatch(text.strip())), bool(re.fullmatch(r"\s*[0-9]{6}\s*", text))
    if sender is None or not (sender == owner or code or (command and owner is None)):
        return
    if not _alone(bot, chat):
        if command and sender == owner:
            _send(bot, chat["id"], PRIVATELY)
        return
    paired = pairing.try_code(data_dir, text, sender, now=now)
    if paired is not None:
        _send(bot, chat["id"], PAIRED if paired else WRONG_CODE)
    elif sender == owner:
        asked = datetime.fromtimestamp(message["date"], VN)
        notes, said = [f"Trả lời muộn: bạn hỏi lúc {asked:%H:%M} ngày {asked:%d/%m}."] if now - asked > LATE_AFTER else [], None
        if voice := message.get("voice"):
            bot.typing(chat["id"])
            text, said = _hear(voice, bot, read)
            notes += [f"Mình nghe: “{text}”"] if text else []
        _reply(bot, chat["id"], lambda: said or _ask(text, read, data_dir=data_dir, chat_id=chat["id"], now=now), "\n".join(notes))
    elif command:
        _send(bot, chat["id"], NOT_PAIRED)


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
        try:
            if note := questions.monthly(data_dir, now=clock()):
                bot.send(*note)
        except Exception as exc:  # noqa: BLE001 - a note must not stop the answers
            log.error("monthly note not sent: %s", type(exc).__name__)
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
