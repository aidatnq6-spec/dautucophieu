"""What an answer of the Telegram bot is made of: the card, the menu, and how days and changes are written."""

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable

Buttons = list[list[tuple[str, str]]]
Read = Callable[..., dict | None]

MENU: Buttons = [[("Hôm nay cần để ý gì", "q:today")], [("Danh mục hôm nay", "q:portfolio"), ("Tiền sắp về", "q:money_in")],
                 [("Luận điểm cần xem lại", "q:theses")], [("Bản tin gần nhất", "q:report"), ("Mùa báo cáo", "q:season")],
                 [("Thị trường", "q:market"), ("Vĩ mô", "q:macro")], [("Vàng", "q:gold"), ("Chiến sự", "q:war")],  # a phone cuts a long name that shares a row
                 [("Hệ thống có lỗi không", "q:health")]]
PUBLIC: Buttons = MENU[4:6]  # market and macro, gold and war
UNDER_BRIEF: Buttons = [[("Hôm nay cần để ý gì", "q:today"), ("Danh mục hôm nay", "q:portfolio")], [("Tất cả câu hỏi", "q:menu")]]
UNREAD = "Chưa đọc được {}: phần mềm trên máy chưa trả lời. Thử lại sau ít phút."


def keyboard(buttons: Buttons) -> dict:
    """The buttons as Telegram takes them."""
    return {"inline_keyboard": [[{"text": label, "callback_data": data} for label, data in row] for row in buttons]}


@dataclass(frozen=True)
class Answer:
    title: str
    lines: list[str]
    buttons: Buttons = field(default_factory=list)
    parts: list[str] | None = None  # ready messages sent as they are, in place of the title and lines


def dmy(iso: str) -> str:
    return "/".join(reversed(iso[:10].split("-")))


def signed(value: str | None, digits: int = 1) -> str:
    if value is None:
        return "chưa có"
    d = (Decimal(str(value)) * 100).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP)
    return f"{'−' if d < 0 else '+' if d > 0 else ''}{abs(d)}%".replace(".", ",")
