"""Chiến lược đã chọn và việc đã làm (spec 2026-12-26 quy trình danh mục): what the owner says they follow, against what the ledger shows, and the four parts
a strategy needs (My Portfolio buổi 3). Each line matches, differs, or says why it cannot be judged; none is a recommendation."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import Field

from .models import ContractModel

NAMES = {"margin": "nắm giữ dài hạn, không vay", "turnover": "mua bán năng động, không vay", "leverage": "nắm giữ, có vay ký quỹ", "both": "mua bán năng động và vay ký quỹ"}
STYLES = {1: "cổ phiếu tăng trưởng vừa và nhỏ", 2: "năng động theo kịch bản thị trường", 3: "cổ phiếu đầu ngành, tái cấu trúc linh hoạt", 4: "chuyên một, hai ngành", 5: "cân bằng cổ phiếu và trái phiếu, tiền gửi"}
TIMES = {"daily": "hằng ngày", "weekly": "hằng tuần", "monthly": "hằng tháng"}


class Strategy(ContractModel):
    choice: Literal["margin", "turnover", "leverage", "both"]
    time: Literal["daily", "weekly", "monthly"]
    max_loss: Decimal = Field(ge=1, le=100, max_digits=5, decimal_places=2, allow_inf_nan=False)  # percent of the portfolio, from its peak
    note: str = Field(default="", max_length=1000)
    style: Literal[1, 2, 3, 4, 5] | None = None  # the lesson's six, less the sixth: short selling and arbitrage are not open to a person here
    goal: Decimal | None = Field(default=None, gt=0, le=100, max_digits=5, decimal_places=2, allow_inf_nan=False)  # percent a year
    method: str = Field(default="", max_length=2000)
    skills: str = Field(default="", max_length=2000)
    plan: str = Field(default="", max_length=2000)
    capital: Literal["own", "loan"] | None = None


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


def _styles(ids: list[int]) -> str:
    return " hoặc ".join(f"{i} ({STYLES[i]})" for i in ids)


def _num(v: Decimal) -> str:
    return format(v.normalize(), "f").replace(".", ",")


def style_checks(s: Strategy, own: dict, fit: dict, record: dict) -> list[dict]:
    """own: own_style(); fit: resource_fit(); record: fund_record(). The chosen strategy and its goal against what is done, the lesson's table and the funds."""
    out = []

    def add(key: str, status: str, text: str) -> None:
        out.append({"id": key, "status": status, "text": text})
    parts = {"mục tiêu": s.goal is not None, "cách làm": bool(s.method.strip()), "năng lực": bool(s.skills.strip()), "kế hoạch hành động": bool(s.plan.strip())}
    absent = [k for k, done in parts.items() if not done]
    add("parts", "unknown" if absent else "ok", f"Đã ghi {4 - len(absent)}/4 phần của một chiến lược" + (f"; còn thiếu {', '.join(absent)}." if absent else "."))
    if s.style is not None:
        chosen = f"Bạn chọn chiến lược {_styles([s.style])}"
        if own["strategy"] is None:
            add("done", "unknown", f"{chosen}; chưa đủ số để biết việc đang làm giống chiến lược nào.")
        else:
            same = own["strategy"] == s.style
            add("done", "ok" if same else "mismatch", f"{chosen}, đúng với việc đang làm." if same else f"{chosen}, còn việc đang làm giống chiến lược {_styles([own['strategy']])} hơn.")
        if not fit["strategies"]:
            add("fit", "unknown", f"{chosen}; chưa có dữ kiện nào để đối chiếu với bảng nguồn lực.")
        elif len(fit["profiles"]) > 1:
            add("fit", "unknown", f"Nguồn lực của bạn nằm giữa nhà đầu tư {' và '.join(fit['profiles'])} của bài nên chưa kết luận.")
        else:
            add("fit", "ok" if s.style in fit["strategies"] else "mismatch", f"{chosen}; bảng của bài xếp nguồn lực của bạn gần nhà đầu tư {fit['profiles'][0]}, hợp chiến lược {_styles(fit['strategies'])}.")
    if s.goal is not None:
        if fit["target"]:
            low, high = fit["target"]
            status, said = ("ok", "nằm trong") if low <= s.goal <= high else ("mismatch", "cao hơn" if s.goal > high else "thấp hơn")
            add("goal", status, f"Mục tiêu {_num(s.goal)}% một năm {said} khoảng {low}% đến {high}% bài ghi cho nhà đầu tư {fit['profiles'][0]}.")
        reached = {code: [y["funds"][code] for y in record["years"] if y["funds"].get(code) is not None] for code in record["falls"] if code != "index"}
        if any(reached.values()):
            add("goal-funds", "info", f"Các quỹ thật đạt từ {_num(s.goal)}% trở lên: " + "; ".join(f"{c} {sum(Decimal(v) * 100 >= s.goal for v in vs)}/{len(vs)} năm" for c, vs in reached.items() if vs) + ".")
    if s.capital is not None:
        add("capital", "info", "Vốn của bạn không chịu lãi vay; bài coi đó là lợi thế để đi chiến lược 3 hoặc 5." if s.capital == "own" else
            "Vốn của bạn có phần đi vay, nên không có lợi thế chi phí vốn thấp mà bài nêu cho chiến lược 3 hoặc 5.")
    return out
