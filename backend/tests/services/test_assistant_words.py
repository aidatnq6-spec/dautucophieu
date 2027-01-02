"""The Telegram bot reads a question as the web assistant does: both run the cases of assistant-cases.json."""

import json
from pathlib import Path

import pytest

from investment_agent.services.assistant_words import parse

SHARED = json.loads((Path(__file__).resolve().parents[3] / "apps/web/src/lib/assistant-cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", SHARED["cases"], ids=lambda c: c["ask"])
def test_a_question_is_read_as_on_the_web(case):
    intent = parse(case["ask"], SHARED["symbols"])
    assert (intent.kind, intent.symbol, intent.focus) == (case["kind"], case.get("symbol"), case.get("focus"))


def test_a_common_word_in_small_letters_is_not_a_ticker():
    assert parse("lãi lỗ hôm nay", ["LAI", "NAY"]).kind == "portfolio"
    assert parse("NAY", ["NAY"]).symbol == "NAY"


@pytest.mark.parametrize("ask,kind", [
    ("thị trường", "market"), ("hôm nay thị trường thế nào", "market"), ("VN-Index", "market"), ("vnindex hôm nay", "market"), ("khối ngoại", "market"),
    ("vĩ mô", "macro"), ("lãi suất", "macro"), ("lạm phát", "macro"), ("tỷ giá hôm nay", "macro"), ("lợi suất trái phiếu", "macro"),
    ("vàng", "gold"), ("giá vàng hôm nay", "gold"), ("SJC", "gold"), ("chiến sự", "war"), ("giá dầu", "war"), ("Iran thế nào rồi", "war"), ("bitcoin", "war"),
    ("lãi tiền gửi", "money_in"), ("bản tin thị trường", "report"), ("hệ thống có lỗi không", "health"), ("danh mục hôm nay", "portfolio")])
def test_public_subjects_are_answered_in_telegram_where_the_web_opens_their_page(ask, kind):
    assert parse(ask, SHARED["symbols"]).kind == kind
