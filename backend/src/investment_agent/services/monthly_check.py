"""Lượt xem hằng tháng: each line reads the tool that already works it out, so the page never says something else than the tool's own page. Personal data; never sent to a model."""

import logging
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from investment_agent.domain.monthly_check import Round, check, marked, month_of
from investment_agent.repositories.personal import RepositoryUnavailable, prefetch, read_scope
from investment_agent.services.allocation_plan import NOTES, quarter_line
from investment_agent.services.buy_context import at_fair_value
from investment_agent.services.deposit_book import book_quotes
from investment_agent.services.index_zones import PLAN, index_view
from investment_agent.services.overview import compose_overview
from investment_agent.services.portfolio_guard import FALL, fall_view, sideways_view
from investment_agent.services.portfolio_links import LEVELS, risk_cards
from investment_agent.services.portfolio_process import process_view
from investment_agent.services.records import read_version
from investment_agent.services.risk_book import RECORD as RISKS, read_lights, risk_book_view

RECORD, TOLD = ("settings", "monthly_check"), ("settings", "monthly_check_told")
FIRST_DAYS = 10  # the note goes on the first run of the month; later than this it would no longer be the start of one
VN = ZoneInfo("Asia/Ho_Chi_Minh")
log = logging.getLogger(__name__)


def _pct(v) -> str:
    return f"{(abs(Decimal(v)) * 100).quantize(Decimal('0.1'), ROUND_HALF_UP)}%".replace(".", ",")


def _vnd(v) -> str:
    return f"{int(Decimal(v).quantize(Decimal(1), ROUND_HALF_UP)):,} đ".replace(",", ".")


def _day(iso: str) -> str:
    return "/".join(reversed(iso.split("-")))


def _zone(repo, owner, data_dir, market, holdings, today):
    v = index_view(repo, owner, data_dir=data_dir, quotes=book_quotes(data_dir, market), holdings=holdings)
    at = ("zone", "Vùng VN-Index", "/allocation")
    if v["plan"] is None:
        return check(*at, "setup", "Chưa đặt vùng điểm nào cho VN-Index.")
    now = v["view"]["now"]
    if now is None:
        return check(*at, "error", "Chưa có giá VN-Index trong kho.")
    row, spot = v["view"]["rows"][now["zone"]], v["position"]
    said = f"VN-Index {Decimal(now['value']):.0f} điểm, đang ở vùng {now['zone'] + 1}: bạn đặt dùng {row['stocks']}% hạn mức cổ phiếu"
    if spot is None:
        return check(*at, "ok", f"{said}; chưa có hạn mức để so ra tiền.")
    if spot["over"] is not None:
        return check(*at, "todo", f"{said}, nhưng đang giữ nhiều hơn mức đó {_vnd(spot['over'])}.", f"{now['zone']}|{row['stocks']}")
    return check(*at, "ok", f"{said}, còn {_vnd(spot['room'])} trong mức đó.")


def _risks(repo, owner, data_dir, market, holdings, today):
    rows = risk_book_view(repo, owner, lights=read_lights(data_dir, today), today=today)["risks"]
    at = ("risks", "Sổ rủi ro", "/macro#so-rui-ro")
    if not rows:
        return check(*at, "setup", "Sổ chưa có rủi ro nào.")
    look = [r for r in rows if r["look"]]
    if look:
        return check(*at, "todo", f"{len(look)} rủi ro nên chấm lại: {', '.join(r['name'] for r in look)}.", "|".join(sorted(f"{r['id']}:{x['key']}" for r in look for x in r["look"])))
    avoid = [r["name"] for r in rows if r["cell"] == "avoid"]
    return check(*at, "ok", f"{len(rows)} rủi ro, không mục nào đến hạn chấm lại." + (f" Đang ở ô Tránh: {', '.join(avoid)}." if avoid else ""))


def _levels(repo, owner, data_dir, market, holdings, today):
    rows = risk_cards(repo, owner, holdings)["stocks"]
    at = ("levels", "Hai mức giá từng mã", "/portfolio#co-cau")
    if not rows:
        return check(*at, "ok", "Chưa nắm mã nào.")
    kept, hit = [s for s, r in rows.items() if r["levels"]], [(s, r) for s, r in rows.items() if r["hit"]]
    bare = sorted(set(rows) - set(kept))
    if hit:
        side = lambda s, r: f"{s} {'lên tới' if r['hit'] == 'up' else 'xuống tới'} {_vnd(r['levels'][r['hit']])}" + (f" (bạn định: {r['levels'][r['hit'] + '_action']})" if r["levels"][r["hit"] + "_action"] else "")  # noqa: E731
        return check(*at, "todo", f"{'; '.join(side(s, r) for s, r in hit)}.", "|".join(sorted(f"{s}:{r['hit']}:{r['levels'][r['hit']]}" for s, r in hit)))
    if not kept:
        return check(*at, "setup", "Chưa mã nào có mức giá để hành động.")
    return check(*at, "ok", f"{len(kept)}/{len(rows)} mã có mức giá, chưa mã nào chạm." + (f" Chưa đặt: {', '.join(bare)}." if bare else ""))


def _fair(repo, owner, data_dir, market, holdings, today):
    v = at_fair_value(repo, owner, holdings, data_dir=data_dir, market=market, today=today)
    at = ("fair", "Mã đã chạm định giá", "/portfolio#co-cau")
    if v["rows"]:
        over = ", ".join(f"{r['symbol']} cao hơn {_pct(r['gap'])}" for r in v["rows"])
        return check(*at, "todo", f"{over} so với định giá: xem lại vai trò của mã.", "|".join(sorted(r["symbol"] for r in v["rows"])))
    return check(*at, "ok", f"Chưa mã nào trong {v['judged']} mã định giá được chạm định giá." if v["judged"] else "Chưa mã nào đang nắm có đủ số để định giá.")


def _fall(repo, owner, data_dir, market, holdings, today):
    v = fall_view(repo, owner, data_dir, today=today)
    a, limit, at = v["account"], v["limit"].replace(".", ","), ("fall", "Mức giảm của cả danh mục", "/portfolio#co-cau")
    if a is None:
        return check(*at, "setup", "Sổ chưa có phiên nào tính được giá trị cả danh mục.")
    if not Decimal(a["change"]):
        return check(*at, "ok", "Cả danh mục đang ở mức cao nhất từ khi có sổ.")
    said = f"Cả danh mục thấp hơn đỉnh {_day(a['peak'])} {_pct(a['change'])}"
    return check(*at, "todo", f"{said}, đã qua ngưỡng {limit}%: xem lại luận điểm từng mã.", f"{a['peak']}|{v['limit']}") if a["hit"] else check(*at, "ok", f"{said}, chưa tới ngưỡng {limit}%.")


def _sideways(repo, owner, data_dir, market, holdings, today):
    v = sideways_view(repo, owner, data_dir, today=today)
    run, t, at = v["run"], v["turnover"], ("sideways", "Mua bán khi thị trường đi ngang", "/process#ket-qua")
    if run is None:
        return check(*at, "error", "Chưa có giá VN-Index trong kho.")
    if not run["sideways"]:
        return check(*at, "ok", f"Thị trường chưa phải đi ngang: mới {run['sessions']} phiên trong biên độ 10%.")
    if t and t["status"] == "over":
        return check(*at, "todo", f"Thị trường đi ngang {run['sessions']} phiên mà bạn đã xoay {_pct(t['share'])} danh mục, trên mức 5–10% của bài.", f"{run['from']}|{t['orders']}")
    return check(*at, "ok", f"Thị trường đi ngang {run['sessions']} phiên" + (f", bạn đã xoay {_pct(t['share'])} danh mục." if t else "; chưa tính được phần đã xoay."))


def _process(repo, owner, data_dir, market, holdings, today):
    v = process_view(repo, owner, data_dir=data_dir, today=today)
    late, never = [s for s in v["steps"] if s["status"] == "overdue"], [s["name"] for s in v["steps"] if s["status"] == "never"]
    off = [c for c in v["checks"] if c["status"] == "mismatch"]
    steps, plan = ("steps", "Tám bước quản lý danh mục", "/process#chien-luoc"), ("strategy", "Chiến lược đã chọn", "/process#chien-luoc")
    first = check(*steps, "todo", "Quá hạn làm lại: " + ", ".join(f"{s['name']} (hạn {_day(s['due'])})" for s in late) + ".", "|".join(f"{s['id']}:{s['due']}" for s in late)) if late else \
        check(*steps, "setup", f"Chưa làm lần nào: {', '.join(never)}.") if never else check(*steps, "ok", "Không bước nào quá hạn.")
    second = check(*plan, "setup", "Chưa ghi chiến lược của bạn.") if v["strategy"] is None else \
        check(*plan, "todo", "Lệch với sổ giao dịch: " + " ".join(c["text"] for c in off), "|".join(f"{c['id']}:{c['text']}" for c in off)[:2000]) if off else check(*plan, "ok", "Không thấy chỗ nào lệch với sổ giao dịch.")
    return [first, second]


def _quarter(repo, owner, data_dir, market, holdings, today):
    line, at = quarter_line(repo, owner, today=today), ("quarter", "Xem lại tỷ trọng hàng quý", "/allocation")
    if line:
        return check(*at, "todo", line, f"{today.year}-Q{(today.month - 1) // 3 + 1}")
    record = read_version(repo, owner, *NOTES, None)
    return check(*at, "ok", "Quý này đã xem lại.") if record and record.payload.get("entries") else check(*at, "setup", "Chưa ghi phiếu quý nào.")


CHECKS = ((_zone, "Vùng VN-Index", "/allocation"), (_risks, "Sổ rủi ro", "/macro#so-rui-ro"), (_fall, "Mức giảm của cả danh mục", "/portfolio#co-cau"), (_levels, "Hai mức giá từng mã", "/portfolio#co-cau"),
          (_fair, "Mã đã chạm định giá", "/portfolio#co-cau"), (_sideways, "Mua bán khi thị trường đi ngang", "/process#ket-qua"), (_process, "Tám bước và chiến lược", "/process#chien-luoc"), (_quarter, "Xem lại tỷ trọng hàng quý", "/allocation"))


def run_checks(repo, owner, *, data_dir: Path, market, now: datetime) -> list[dict]:
    """A line that cannot be worked out says so and leaves the others standing; the owner's records being out of reach stops them all."""
    prefetch(getattr(repo, "authoritative", repo), owner, [RECORD, PLAN, RISKS, FALL, LEVELS, NOTES])
    today, holdings, out = now.astimezone(VN).date(), compose_overview(repo, owner, market, now)["holdings"], []
    for make, name, href in CHECKS:
        try:
            made = make(repo, owner, Path(data_dir), market, holdings, today)
        except RepositoryUnavailable:
            raise
        except Exception as exc:  # noqa: BLE001 - one tool failing must not hide the rest; the type only, never the owner's figures
            log.warning("monthly check %s failed: %s", make.__name__, type(exc).__name__)
            made = check(make.__name__.strip("_"), name, href, "error", "Chưa đọc được mục này; mở trang của mục để xem.")
        out += made if isinstance(made, list) else [made]
    return out


def read_rounds(repo, owner) -> tuple[list[Round], int]:
    record = read_version(repo, owner, *RECORD, None)
    return ([Round.model_validate(r) for r in record.payload.get("rounds", [])], record.version) if record else ([], 0)


def month_view(repo, owner, checks: list[dict], *, now: datetime) -> dict:
    rounds, version = read_rounds(repo, owner)
    month = month_of(now.astimezone(VN).date())
    current = next((r for r in rounds if r.month == month), None)
    return {"version": version, "month": month, "checks": marked(checks, current), "closed_on": current.closed_on.isoformat() if current and current.closed_on else None, "note": current.note if current else "",
            "past": [{"month": r.month, "closed_on": r.closed_on.isoformat() if r.closed_on else None, "note": r.note, "left": r.left} for r in reversed(rounds) if r.closed_on]}


def month_remind_run(repo, owner, *, data_dir: Path, market, now: datetime, send, request_id: str) -> dict:
    """One note at the start of a month: how many lines need a look and their names, never the amounts. Nothing once told, or once the month is closed; marked only once sent."""
    today = now.astimezone(VN).date()
    month, record = month_of(today), read_version(repo, owner, *TOLD, None)
    if today.day > FIRST_DAYS or (record and record.payload.get("month") == month):
        return {"due": 0, "sent": False}
    rounds, _ = read_rounds(repo, owner)
    if any(r.month == month and r.closed_on for r in rounds):
        return {"due": 0, "sent": False}
    with read_scope():
        checks = run_checks(repo, owner, data_dir=data_dir, market=market, now=now)
    names = lambda status: [c["name"] for c in checks if c["status"] == status]  # noqa: E731
    todo, unread, unset = names("todo"), names("error"), names("setup")
    lines = [f"Lượt xem tháng {today:%m/%Y}: " + (f"{len(todo)} việc cần xem." if todo else "không có việc nào cần xem."), *(f"• {n}" for n in todo)]
    if unread:
        lines.append(f"Chưa đọc được: {', '.join(unread)}.")
    if unset:
        lines.append(f"Chưa đặt hoặc chưa làm: {', '.join(unset)}.")
    before = month_of(today.replace(day=1) - timedelta(days=1))
    begun = next((r for r in rounds if r.month == before), None)
    if not (begun and begun.closed_on) and (begun or (record and record.payload.get("month") == before)):  # told or begun last month, never closed (owner, 27/12/2026)
        lines.append(f"Lượt tháng {'/'.join(reversed(before.split('-')))} chưa khép (chưa bấm Xong lượt).")
    last = next((r for r in reversed(rounds) if r.month < month and r.closed_on), None)
    if last and last.left:
        lines.append(f"Lượt tháng {'/'.join(reversed(last.month.split('-')))} còn để lại: {', '.join(last.left)}.")
    if not send("\n".join([*lines, "Mở menu Tài sản, mục Lượt xem hằng tháng."])):
        return {"due": 1, "sent": False}
    repo.write(owner, *TOLD, {"month": month}, expected_version=record.version if record else 0, request_id=request_id)
    return {"due": 1, "sent": True}
