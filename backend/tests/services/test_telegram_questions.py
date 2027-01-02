"""Câu bot chưa hiểu (Hỏi đáp qua Telegram, bước 3, 02/01/2027): kept on this machine, taught by the owner in Cài đặt."""

from datetime import datetime, timedelta, timezone

import pytest

from investment_agent.services import telegram_questions as q

NOW = datetime(2027, 1, 2, 14, 0, tzinfo=timezone.utc)


def texts(tmp_path):
    return [(u["text"], u["count"]) for u in q.view(tmp_path)["unknown"]]


def test_a_question_is_kept_once_with_how_often_it_was_asked(tmp_path):
    q.keep(tmp_path, "Tình hình sao rồi?", chat_id=5, now=NOW)
    q.keep(tmp_path, "  tinh hinh SAO roi ", chat_id=5, now=NOW + timedelta(days=1))
    q.keep(tmp_path, "abc", chat_id=5, now=NOW + timedelta(days=2))
    assert texts(tmp_path) == [("Tình hình sao rồi?", 2), ("abc", 1)]  # the most asked first
    assert q.view(tmp_path)["unknown"][0]["last"] == (NOW + timedelta(days=1)).isoformat()


@pytest.mark.parametrize("text", ["", "   ", "??", "👍"])
def test_a_message_without_words_is_not_kept(tmp_path, text):
    q.keep(tmp_path, text, chat_id=5, now=NOW)
    assert texts(tmp_path) == []


def test_the_list_stays_short_and_loses_the_oldest(tmp_path):
    for i in range(q.MAX_KEPT + 5):
        q.keep(tmp_path, f"cau {i}", chat_id=5, now=NOW + timedelta(minutes=i))
    kept = [t for t, _ in texts(tmp_path)]
    assert len(kept) == q.MAX_KEPT and "cau 4" not in kept and "cau 5" in kept
    q.keep(tmp_path, "x" * 900, chat_id=5, now=NOW + timedelta(days=1))
    assert max(len(t) for t, _ in texts(tmp_path)) == q.MAX_TEXT


def test_a_taught_question_gets_its_answer_also_inside_a_longer_one(tmp_path):
    q.keep(tmp_path, "Tình hình sao rồi?", chat_id=5, now=NOW)
    item = q.view(tmp_path)["unknown"][0]["id"]
    assert q.teach(tmp_path, item, "portfolio")
    assert q.taught(tmp_path, "tinh hinh sao roi bot ơi") == "portfolio" and q.taught(tmp_path, "tinh hinh") is None
    assert q.taught(tmp_path, "tinh hinh sao roingay") is None
    view = q.view(tmp_path)
    assert view["unknown"] == [] and view["taught"] == [{"id": item, "text": "Tình hình sao rồi?", "kind": "portfolio", "label": "Danh mục hôm nay"}]
    assert q.forget(tmp_path, item) and q.taught(tmp_path, "tinh hinh sao roi") is None and not q.forget(tmp_path, item)


def test_only_a_kept_question_and_a_known_answer_can_be_taught(tmp_path):
    q.keep(tmp_path, "abc", chat_id=5, now=NOW)
    item = q.view(tmp_path)["unknown"][0]["id"]
    assert not q.teach(tmp_path, item, "unknown") and not q.teach(tmp_path, "nope", "today") and texts(tmp_path) == [("abc", 1)]
    assert q.drop(tmp_path, item) and texts(tmp_path) == [] and not q.drop(tmp_path, item)
    assert {a["kind"] for a in q.view(tmp_path)["answers"]} == {"today", "portfolio", "money_in", "theses", "report", "health", "season", "market", "macro", "gold", "war", "margin"}


def test_each_month_says_once_how_many_are_waiting(tmp_path):
    at = lambda d, h=9, m=2: datetime(2027, m, d, h, tzinfo=timezone(timedelta(hours=7)))  # noqa: E731
    q.keep(tmp_path, "abc", chat_id=5, now=NOW)
    assert q.monthly(tmp_path, now=NOW) is None  # the month it started in
    assert q.monthly(tmp_path, now=at(1, 7)) is None  # before 08:00
    chat, text = q.monthly(tmp_path, now=at(1))
    assert chat == 5 and "1 câu" in text and "abc" not in text  # the group may have someone new in it
    assert q.monthly(tmp_path, now=at(1, 10)) is None and q.monthly(tmp_path, now=at(20)) is None
    q.drop(tmp_path, q.view(tmp_path)["unknown"][0]["id"])
    assert q.monthly(tmp_path, now=at(1, m=3)) is None
    q.keep(tmp_path, "def", chat_id=5, now=at(5, m=3))
    assert q.monthly(tmp_path, now=at(6, m=3)) is None  # waits for the next month
    assert q.monthly(tmp_path, now=at(2, m=4)) is not None


def test_a_damaged_file_is_an_empty_list(tmp_path):
    (tmp_path / "telegram-chat").mkdir()
    (tmp_path / "telegram-chat" / "unknown.json").write_text("{", encoding="utf-8")
    assert texts(tmp_path) == []
