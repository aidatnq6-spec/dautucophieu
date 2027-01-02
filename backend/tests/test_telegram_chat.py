"""The Telegram listener (Hỏi đáp qua Telegram, 02/01/2027): the paired account, its private chat, and nobody else."""

import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from investment_agent import telegram_chat as tc
from investment_agent.services import telegram_pairing as pairing

NOW = datetime(2027, 1, 2, 14, 0, tzinfo=timezone.utc)
ME, STRANGER, GROUP = 1001, 2002, -500
TOKEN = "123456789:" + "t" * 35
WATCH = {"rows": [{"ticker": "FPT", "close": "95000", "date": "2026-12-31", "change_1d": "0.01", "change_20d": "0.02", "held": False}]}


class FakeBot:
    def __init__(self, batches=()):
        self.sent, self.acked, self.offsets, self.batches = [], [], [], list(batches)

    def send(self, chat_id, text, buttons=None):
        self.sent.append((chat_id, text, buttons))

    count = 5

    def members(self, chat_id):
        if isinstance(self.count, Exception):
            raise self.count
        return self.count

    def typing(self, chat_id):
        pass

    def voice(self, file_id):
        if file_id == "lost":
            raise tc.ChatError("http_400")
        return b"OggS"

    def ack(self, callback_id):
        self.acked.append(callback_id)

    def updates(self, offset):
        self.offsets.append(offset)
        if not self.batches:
            raise KeyboardInterrupt  # ends the loop under test
        batch = self.batches.pop(0)
        if isinstance(batch, Exception):
            raise batch
        return batch


def message(text, user=ME, chat=None, kind="private", at=NOW, number=1):
    return {"update_id": number, "message": {"date": int(at.timestamp()), "text": text, "from": {"id": user}, "chat": {"id": chat or user, "type": kind}}}


def press(data, user=ME, chat=None, kind="private"):
    return {"update_id": 1, "callback_query": {"id": "cb", "data": data, "from": {"id": user}, "message": {"chat": {"id": chat or user, "type": kind}}}}


@pytest.fixture
def home(tmp_path):
    pairing.try_code(tmp_path, pairing.new_code(tmp_path, now=NOW), ME, now=NOW)
    return tmp_path


def read(path, body=None):
    return {"watchlist": WATCH}.get(path)


def handled(update, home, read=read, now=NOW):
    bot = FakeBot()
    tc.handle(update, bot=bot, read=read, data_dir=home, now=now)
    return bot


def test_the_owner_asks_a_ticker_and_presses_a_button(home):
    (chat, text, buttons), = handled(message("fpt"), home).sent
    assert chat == ME and text.startswith("FPT\nGiá 95.000 đ") and buttons[0][0] == ("Định giá", "s:FPT:valuation")
    bot = handled(press("s:FPT:valuation"), home)
    assert bot.acked == ["cb"] and "Chưa đọc được định giá" in bot.sent[0][1]
    assert "Chưa đọc được báo cáo quý" in handled(press("s:FPT:season"), home).sent[0][1] and "Mùa báo cáo" in handled(press("q:season"), home).sent[0][1]
    assert "Hôm nay cần để ý" in handled(press("q:today"), home).sent[0][1]


@pytest.mark.parametrize("command", ["/menu", "/start", "/menu@some_bot", "menu"])
def test_the_menu_shows_every_question(home, command):
    (_, _, buttons), = handled(message(command), home).sent
    assert sum(len(r) for r in buttons) == 11


@pytest.mark.parametrize("update", [message("FPT", user=STRANGER), message("123456", user=STRANGER), press("q:portfolio", user=STRANGER), message("FPT", chat=GROUP, kind="group"),
                                    message("/menu", user=STRANGER, chat=GROUP, kind="group"),
                                    press("q:nope"), press("s:FPT"), {"update_id": 1}, {"update_id": 1, "message": {"chat": {"id": GROUP, "type": "channel"}}}])
def test_strangers_groups_and_odd_updates_get_no_answer(home, update):
    asked = []
    assert handled(update, home, read=lambda *a: asked.append(a)).sent == [] and asked == []


def test_a_command_in_the_group_is_told_to_write_privately(home):
    (chat, text, buttons), = handled(message("/menu@bot", chat=GROUP, kind="supergroup"), home).sent
    assert chat == GROUP and "nhắn riêng" in text and not buttons


def test_a_photo_from_the_owner_gets_the_menu(home):
    update = message("x")
    del update["message"]["text"]
    assert "chưa hiểu" in handled(update, home).sent[0][1]


def test_the_account_is_paired_by_sending_the_code_privately(tmp_path):
    assert handled(message("FPT"), tmp_path).sent == []  # nobody is paired yet
    code = pairing.new_code(tmp_path, now=NOW)
    assert handled(message(code, chat=GROUP, kind="group"), tmp_path).sent == [] and pairing.owner_id(tmp_path) is None
    assert "không đúng" in handled(message(f"{(int(code) + 1) % 10**6:06d}"), tmp_path).sent[0][1]
    assert "Đã ghép" in handled(message(code), tmp_path).sent[0][1] and pairing.owner_id(tmp_path) == ME


def test_unpaired_means_no_answer(home):
    pairing.unpair(home)
    assert handled(message("FPT"), home).sent == [] and handled(press("q:portfolio"), home).sent == []


def test_a_question_asked_while_the_machine_slept_is_answered_as_late(home):
    late = handled(message("FPT", at=NOW - timedelta(hours=3)), home).sent[0][1]
    assert late.startswith("Trả lời muộn: bạn hỏi lúc 18:00 ngày 02/01.") and "Giá 95.000 đ" in late
    assert "muộn" not in handled(message("FPT", at=NOW - timedelta(seconds=90)), home).sent[0][1]


def test_an_unread_watchlist_is_not_taken_for_an_unknown_question(home):
    out = handled(message("FPT"), home, read=lambda *a: None).sent[0][1]
    assert "Chưa đọc được" in out and "chưa hiểu" not in out


def test_an_error_while_answering_is_said_and_names_no_figure_in_the_log(home, caplog):
    def broken(path, body=None):
        return WATCH if path == "watchlist" else {"secret": "987654321"}
    assert "Có lỗi" in handled(message("danh mục"), home, read=broken).sent[0][1]
    assert "KeyError" in caplog.text and "987654321" not in caplog.text and str(ME) not in caplog.text and "danh mục" not in caplog.text


def test_a_long_answer_is_split_and_only_its_last_part_has_buttons(home):
    items = [{"level": "low", "text": "x" * 1500}] * 6
    sent = handled(message("FPT"), home, read=lambda p, b=None: WATCH if p == "watchlist" else None).sent
    assert len(sent) == 1
    sent = handled(press("q:today"), home, read=lambda p, b=None: {"attention": {"items": items}}).sent
    assert len(sent) > 1 and all(len(t) <= 4096 for _, t, _ in sent)
    brief = handled(press("q:report"), home, read=lambda p, b=None: {"reports": [{"report_id": "r"}]} if p == "reports" else {"parts": ["a", "b"]}).sent
    assert [t for _, t, _ in brief] == ["a", "b"]


def test_the_loop_confirms_each_update_goes_on_after_a_failure_and_beats(home, monkeypatch):
    bot = FakeBot([[message("FPT", number=7), message("FPT", number=8)], tc.ChatError("http_502"), [], []])
    real, calls, slept = tc.handle, [], []

    def once_broken(update, **kw):
        calls.append(update["update_id"])
        if len(calls) == 1:
            raise RuntimeError("boom")
        real(update, **kw)
    monkeypatch.setattr(tc, "handle", once_broken)
    with pytest.raises(KeyboardInterrupt):
        tc.listen(bot, read=read, data_dir=home, clock=lambda: NOW, sleep=slept.append)
    assert calls == [7, 8] and len(bot.sent) == 1 and bot.offsets == [None, 9, 9, 9, 9] and slept == [5]
    assert not pairing.silent(home, now=NOW)


def test_a_listener_that_cannot_reach_telegram_does_not_beat(home):
    with pytest.raises(KeyboardInterrupt):
        tc.listen(FakeBot([tc.ChatError("http_401")] * 6), read=read, data_dir=home, clock=lambda: NOW, sleep=(slept := []).append)
    assert pairing.silent(home, now=NOW) and slept == [5, 10, 20, 40, 60, 60]


def test_what_goes_to_telegram(caplog):
    seen = []

    def server(request):
        seen.append((request.url.path.rsplit("/", 1)[1], json.loads(request.content)))
        return httpx.Response(200, json={"ok": True, "result": [{"update_id": 5}] if "getUpdates" in str(request.url) else {"message_id": 1}})
    bot = tc.Bot(TOKEN, httpx.Client(transport=httpx.MockTransport(server)))
    assert bot.updates(None) == [{"update_id": 5}] and bot.updates(6)
    bot.send(ME, "chào", [[("Định giá", "s:FPT:valuation")]])
    bot.ack("cb")
    names = [n for n, _ in seen]
    assert names == ["getUpdates", "getUpdates", "sendMessage", "answerCallbackQuery"]
    assert seen[0][1] == {"timeout": 50, "allowed_updates": ["message", "callback_query"]} and seen[1][1]["offset"] == 6
    assert seen[2][1]["reply_markup"] == {"inline_keyboard": [[{"text": "Định giá", "callback_data": "s:FPT:valuation"}]]}
    down = tc.Bot(TOKEN, httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(409, json={"ok": False}))))
    with pytest.raises(tc.ChatError, match="^http_409$"):
        down.updates(None)
    down.ack("cb")  # an old button press Telegram no longer accepts: the answer is still sent
    assert TOKEN not in caplog.text and TOKEN not in repr(bot)


def test_pages_are_read_with_the_signed_internal_api():
    from fastapi.testclient import TestClient

    from investment_agent.api.app import create_app
    from investment_agent.api.auth import InternalAuthSettings
    settings = InternalAuthSettings("owner-1", "a" * 32, "b" * 32)
    client = TestClient(create_app(settings, clock=lambda: 1_800_000_000), base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    statuses = []
    client.event_hooks["response"].append(lambda r: statuses.append(r.status_code))
    page = tc.reader(settings, client, clock=lambda: 1_800_000_000)
    assert page("watchlist") is None and page("notifications/preview", {"report_id": "a" * 32}) is None
    assert statuses == [503, 503]  # signed correctly (not 401), no personal store in this test
    gone = tc.reader(settings, httpx.Client(transport=httpx.MockTransport(lambda r: (_ for _ in ()).throw(httpx.ConnectError("x")))))
    assert gone("watchlist") is None


def test_a_windows_task_keeps_the_listener_running_and_an_update_restarts_it():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2] / "scripts" / "windows"
    run, tasks, update, restart = ((root / n).read_text(encoding="utf-8-sig") for n in
                                   ("run-telegram-chat.ps1", "register-tasks.ps1", "update-app.ps1", "restart-telegram-chat.ps1"))
    assert "Import-LocalEnv" in run and "investment_agent.telegram_chat" in run
    assert "InvestmentAgent-TelegramChat" in tasks and "run-telegram-chat.ps1" in tasks
    assert "$chatName" in tasks.split("if ($Unregister)")[1].split("return")[0]
    assert "-Only $chatName" not in tasks and "$Only -eq $chatName" in tasks  # can be registered alone
    assert update.index("start-app.ps1") < update.index("restart-telegram-chat.ps1")
    steps = [restart.index(s) for s in ("Get-ScheduledTask", "'Disabled'", "Stop-ScheduledTask", r"investment_agent\.telegram_chat", "Start-ScheduledTask")]
    assert steps == sorted(steps)


# The owner's own group (02/01/2027): only they and the bot are in it, so it is as private as the private chat.
HOME_GROUP = -100777


def in_group(update, home, members, **kw):
    bot = FakeBot()
    bot.count = members
    tc.handle(update, bot=bot, read=read, data_dir=home, now=NOW, **kw)
    return bot.sent


def test_a_group_of_the_owner_and_the_bot_is_answered_like_the_private_chat(home):
    (chat, text, _), = in_group(message("FPT", chat=HOME_GROUP, kind="supergroup"), home, 2)
    assert chat == HOME_GROUP and "Giá 95.000 đ" in text
    assert "Hôm nay cần để ý" in in_group(press("q:today", chat=HOME_GROUP, kind="group"), home, 2)[0][1]
    assert len(in_group(press("q:menu", chat=HOME_GROUP, kind="group"), home, 2)[0][2]) > 3


@pytest.mark.parametrize("members", [3, tc.ChatError("http_500")])
def test_someone_else_in_the_group_or_an_unknown_count_gives_no_figure(home, members):
    (_, text, buttons), = in_group(press("q:portfolio", chat=HOME_GROUP, kind="group"), home, members)
    assert "nhắn riêng" in text and not buttons
    assert in_group(message("danh mục", chat=HOME_GROUP, kind="group"), home, members) == []  # talk in a shared group is left alone
    assert in_group(press("q:portfolio", user=STRANGER, chat=HOME_GROUP, kind="group"), home, 2) == []


def test_the_account_can_be_paired_in_its_own_group(tmp_path):
    code = pairing.new_code(tmp_path, now=NOW)
    assert in_group(message(code, chat=HOME_GROUP, kind="group"), tmp_path, 3) == [] and pairing.owner_id(tmp_path) is None
    assert "Đã ghép" in in_group(message(code, chat=HOME_GROUP, kind="group"), tmp_path, 2)[0][1] and pairing.owner_id(tmp_path) == ME


def test_the_menu_before_pairing_says_what_to_do(tmp_path):
    (_, text, buttons), = handled(message("/menu"), tmp_path).sent
    assert "Chưa ghép tài khoản" in text and "Tạo mã ghép" in text and not buttons
    assert handled(message("FPT"), tmp_path).sent == []


def test_the_member_count_asks_telegram():
    bot = tc.Bot(TOKEN, httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"ok": True, "result": 2}))))
    assert bot.members(HOME_GROUP) == 2


def test_margin_is_answered(home):
    assert "Dư nợ cho vay" in handled(message("Margin đang thế nào"), home).sent[0][1]


def test_a_question_it_does_not_know_is_kept_and_answered_once_taught(home, caplog):
    from investment_agent.services import telegram_questions as questions
    (_, text, _), = handled(message("Tình hình sao rồi"), home).sent
    assert "chưa hiểu" in text and "Cài đặt" in text
    for known in (message("FPT"), message("/menu"), message("thị trường")):
        handled(known, home)
    handled(message("câu lạ"), home, read=lambda *a: None)  # the watchlist could not be read: perhaps a ticker, not an odd question
    (kept,) = questions.view(home)["unknown"]
    assert kept["text"] == "Tình hình sao rồi" and "nh h" not in caplog.text
    questions.teach(home, kept["id"], "today")
    assert "Hôm nay cần để ý" in handled(message("tình hình sao rồi bot"), home).sent[0][1]


def test_the_loop_sends_the_monthly_note(home):
    from investment_agent.services import telegram_questions as questions
    handled(message("câu lạ quá"), home)
    days = iter([NOW, NOW, NOW + timedelta(days=35), NOW + timedelta(days=35)])
    last = [NOW]

    def clock():
        last[0] = next(days, last[0])
        return last[0]
    bot = FakeBot([[], [], [], []])
    with pytest.raises(KeyboardInterrupt):
        tc.listen(bot, read=read, data_dir=home, clock=clock, sleep=lambda s: None)
    assert [t for _, t, _ in bot.sent if "chưa hiểu" in t] and len(bot.sent) == 1
    assert questions.view(home)["unknown"]


def spoken(seconds=2, file_id="v1", **kw):
    update = message("", **kw)
    del update["message"]["text"]
    update["message"]["voice"] = {"file_id": file_id, "duration": seconds}
    return update


def hearing(result):
    return lambda path, body=None: result if path == "speech" else read(path, body)


def test_a_voice_message_is_answered_and_says_what_was_heard(home):
    (_, text, _), = handled(spoken(), home, read=hearing({"text": "giá FPT", "choices": []})).sent
    assert text.startswith("Mình nghe: “giá FPT”\nFPT\nGiá 95.000 đ")


def test_an_unsure_ticker_is_asked_not_guessed(home):
    from investment_agent.services import telegram_questions as questions
    heard = {"text": "Định giá vở cơ bở", "choices": [{"symbol": "VHC", "text": "Định giá VHC"}, {"symbol": "VCB", "text": "Định giá VCB"}]}
    (_, text, buttons), = handled(spoken(), home, read=hearing(heard)).sent
    assert "mã nào" in text and buttons == [[("VHC", "s:VHC:valuation"), ("VCB", "s:VCB:valuation")]]
    assert questions.view(home)["unknown"] == []


def test_a_voice_message_that_cannot_be_heard_says_why(home):
    assert "30 giây" in handled(spoken(31), home).sent[0][1]
    assert "Chưa nghe được" in handled(spoken(), home).sent[0][1]  # the app has no listener
    assert "Chưa nghe được" in handled(spoken(file_id="lost"), home).sent[0][1]
    assert "không nghe thấy" in handled(spoken(), home, read=hearing({"text": "", "choices": []})).sent[0][1].lower()


def test_only_the_owner_is_heard(home):
    def never(path, body=None):
        raise AssertionError("a stranger's voice was read")
    assert handled(spoken(user=999), home, read=never).sent == []
