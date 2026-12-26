"""Chiến lược đã chọn và việc đã làm (spec 2026-12-26 quy trình danh mục): what the owner says they follow, against what the ledger shows. Each line matches,
differs, or says why it cannot be judged; none is a recommendation."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import Field

from .models import ContractModel

NAMES = {"margin": "nắm giữ dài hạn, không vay", "turnover": "mua bán năng động, không vay", "leverage": "nắm giữ, có vay ký quỹ", "both": "mua bán năng động và vay ký quỹ"}
TIMES = {"daily": "hằng ngày", "weekly": "hằng tuần", "monthly": "hằng tháng"}


class Strategy(ContractModel):
    choice: Literal["margin", "turnover", "leverage", "both"]
    time: Literal["daily", "weekly", "monthly"]
    max_loss: Decimal = Field(ge=1, le=100, max_digits=5, decimal_places=2, allow_inf_nan=False)  # percent of the portfolio, from its peak
    note: str = Field(default="", max_length=1000)


def _pct(ratio: str, digits: str = "1") -> str:
    return f"{(Decimal(ratio) * 100).quantize(Decimal(digits), ROUND_HALF_UP)}%".replace(".", ",")


def _dmy(iso: str) -> str:
    return "/".join(reversed(iso.split("-")))


def _turnover(active: bool, r: dict) -> tuple[str, str]:
    said = f"Năm {r['year']}{' đến nay' if r['partial'] else ''}: vòng quay {_pct(r['turnover'])}"
    if r["fast"]:
        return ("ok", f"{said}, đúng kiểu năng động (từ 200% một năm).") if active else ("mismatch", f"{said}, là mua bán năng động (từ 200% một năm), trong khi bạn chọn nắm giữ.")
    if not active:
        return "ok", f"{said}, dưới 200% một năm, đúng kiểu nắm giữ."
    return ("unknown", f"{said}, chưa đủ một năm nên chưa kết luận.") if r["partial"] else ("mismatch", f"{said}, dưới 200% một năm, trong khi bạn chọn mua bán năng động.")


def _debt(borrows: bool, r: dict) -> tuple[str, str]:
    if r["debt"] == "undeclared":
        return "unknown", f"Năm {r['year']}: chưa khai vay ký quỹ nên chưa đối chiếu được."
    has = r["debt"] == "some"
    said = f"Năm {r['year']}: {'có' if has else 'không'} vay ký quỹ"
    return ("ok", f"{said}, đúng như đã chọn.") if has == borrows else ("mismatch", f"{said}, trong khi bạn chọn {'có' if borrows else 'không'} vay.")


def strategy_checks(s: Strategy, rows: list[dict], fallen: dict | None) -> list[dict]:
    """rows: the latest years, newest first, each {year, turnover, partial, fast, debt: none|some|undeclared, trade_days, weeks, months}; fallen: return_sources.fall()."""
    out = []

    def add(key: str, status: str, text: str) -> None:
        out.append({"id": key, "status": status, "text": text})
    if s.choice == "both" and s.time != "daily":
        add("lesson", "mismatch", f"Bài học dành cách vừa quay vòng nhanh vừa vay cho người bám bảng hằng ngày; bạn dành thời gian {TIMES[s.time]}.")
    for r in rows:
        add(f"turnover-{r['year']}", *_turnover(s.choice in ("turnover", "both"), r))
        add(f"debt-{r['year']}", *_debt(s.choice in ("leverage", "both"), r))
        if s.time != "daily":
            periods, unit = (r["weeks"], "tuần") if s.time == "weekly" else (r["months"], "tháng")
            more = r["trade_days"] > periods
            add(f"time-{r['year']}", "mismatch" if more else "ok",
                f"Năm {r['year']}: {r['trade_days']} ngày có lệnh trong {periods} {unit}, {'dày hơn' if more else 'không quá'} nhịp {TIMES[s.time]} bạn dành cho thị trường.")
    limit = format(s.max_loss.normalize(), "f").replace(".", ",")
    if fallen is None:
        add("loss", "unknown", "Chưa có chuỗi Hiệu suất nên chưa biết danh mục từng giảm sâu nhất bao nhiêu.")
    else:
        past = Decimal(fallen["deepest"]) * 100 > s.max_loss
        when = f" ({_dmy(fallen['peak'])} đến {_dmy(fallen['trough'])})" if Decimal(fallen["deepest"]) else ""
        add("loss", "mismatch" if past else "ok", f"Danh mục từng giảm sâu nhất {_pct(fallen['deepest'], '0.1')} từ đỉnh{when}, {'quá' if past else 'trong'} mức {limit}% bạn chịu được. "
                                                  f"Hiện thấp hơn đỉnh {_pct(fallen['now'], '0.1')}.")
    return out
