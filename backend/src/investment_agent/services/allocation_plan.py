"""Kịch bản phân bổ (My Portfolio buổi 2; owner, 26/12/2026): the page's one read — lời kỳ vọng và lỗ tối đa of the mix, the P × Q cell with the owner's share for it, and
the quarter's note. Personal data; never sent to a model."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.cycle_targets import LAYERS, CycleTargets, compare_mix
from investment_agent.domain.deploy_scenario import SLOW, DeployPlan, cell_change, cell_now, cell_record, deploy_position, readings
from investment_agent.domain.floor_returns import growth_between
from investment_agent.domain.mix_fall import deepest_fall, index_fall
from investment_agent.domain.mix_outlook import Outlook, against_limit, outlook, past
from investment_agent.domain.portfolio_strategy import Strategy
from investment_agent.domain.quarter_review import change_effects, months_change, quarter_of, reviewed
from investment_agent.domain.rate_cycle import US, VIETNAM, rate_cycle
from investment_agent.domain.yield_gap import gap_now, gap_record
from investment_agent.domain.yield_rule import yield_rule
from investment_agent.market.hnx_yield import yield_months
from investment_agent.market.hose_joined import crosses
from investment_agent.market.index_turnover import turnover
from investment_agent.market.leading import MacroStore
from investment_agent.market.series import SeriesStore
from investment_agent.repositories.personal import prefetch
from investment_agent.services.allocation_reasons import RECORD as REASONS, read_reasons
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.floor import floor_view, month_growths, span_inputs
from investment_agent.services.records import read_version

OUTLOOK, DEPLOY, NOTES = ("settings", "layer_outlook"), ("settings", "deploy_plan"), ("settings", "quarter_notes")
CELL_NAMES = {"cheap_strong": "rẻ, tiền mạnh", "cheap_weak": "rẻ, tiền yếu", "dear_strong": "đắt, tiền mạnh", "dear_weak": "đắt, tiền yếu"}
TOLD = ("settings", "deploy_cell_told")
TARGETS, STRATEGY = ("settings", "cycle_targets"), ("settings", "strategy")


def current_cycle(data_dir: Path, *, today: date) -> dict:
    store = MacroStore(data_dir)
    return rate_cycle({i: [(date.fromisoformat(o["date"]), o["value"]) for o in store.read(i)] for i in (*VIETNAM, *US)}, today=today)


def bond_points(data_dir: Path) -> list[tuple[date, str]]:
    """The daily ten-year yield, and HNX's month ends (the same par yield) before its first day."""
    daily = [(date.fromisoformat(o["date"]), o["value"]) for o in MacroStore(data_dir).read("vn10y")]
    return [p for p in yield_months(data_dir) if not daily or p[0] < daily[0][0]] + daily


def _index(data_dir: Path) -> dict[date, float]:
    return {t.date(): v for t, v in SeriesStore(Path(data_dir) / "trend-sources").read("VNINDEX-1d")}


def _pe(data_dir: Path) -> dict[date, float]:
    """VNDirect's own P/E from 15/12/2017, the app's before it."""
    store = SeriesStore(Path(data_dir) / "index-valuation")
    return {t.date(): v for key in ("VNINDEX-pe-calc-1d", "VNINDEX-pe-1d") for t, v in store.read(key) if v}


def _cells(data_dir: Path) -> list[dict]:
    return readings(_pe(data_dir), turnover(data_dir))


def turnover_scope(value: dict[date, float], day: date) -> bool:
    """Whether the sessions behind the cell of `day` lie on both sides of the day 299 tickers came from HNX (spec 2027-01-01)."""
    days = [d for d in sorted(value) if d <= day][-SLOW:]
    return bool(days) and crosses(days[0], days[-1])


def _now(data_dir: Path, cells: list[dict]) -> dict | None:
    now = cell_now(cells)
    return now and {**now, "scope_change": turnover_scope(turnover(data_dir), date.fromisoformat(now["date"]))}


def _rows(budget: dict, mix) -> list[dict]:
    """Every layer now against the target in force, or alone when none is set."""
    pyramid = budget.get("pyramid")
    if pyramid is None:
        return []
    zero = {k: "0" for k in LAYERS}
    rows = compare_mix(pyramid["layers"], base=Decimal(pyramid["base"]), mix=mix or CycleTargets.model_validate({"up": {**zero, "deposit": "100"}}).up)
    return rows if mix else [{**r, "target": None, "gap": None} for r in rows]


def _mix_view(share: dict[str, Decimal] | None, typed: Outlook, years: list[dict], months: dict[str, dict], limit: Decimal | None) -> dict | None:
    if share is None:
        return None
    assumed, was = outlook(share, typed), past(share, years)
    fall = deepest_fall(share, months)
    fell = format(-Decimal(fall["rate"]), "f") if fall and Decimal(fall["rate"]) < 0 else None  # the limit is a fall from the peak, so it is weighed against one
    return {"shares": {k: format(v, "f") for k, v in share.items()}, "assumed": assumed, "past": was, "fall": fall, "limit": against_limit(assumed["loss"], limit), "past_limit": against_limit(fell, limit)}


def allocation_view(repo, owner, *, data_dir: Path, quotes: dict, today: date) -> dict:
    data_dir = Path(data_dir)  # the app may hold it as text
    prefetch(getattr(repo, "authoritative", repo), owner, [OUTLOOK, DEPLOY, NOTES, TARGETS, STRATEGY, REASONS])
    read = lambda key: read_version(repo, owner, *key, None)  # noqa: E731
    stored = {"outlook": read(OUTLOOK), "deploy": read(DEPLOY), "quarter": read(NOTES)}
    typed = Outlook.model_validate(stored["outlook"].payload) if stored["outlook"] else Outlook()
    plan = DeployPlan.model_validate(stored["deploy"].payload) if stored["deploy"] else None
    notes = list(stored["quarter"].payload.get("entries", [])) if stored["quarter"] else []
    targets, strategy = read(TARGETS), read(STRATEGY)
    limit = Strategy.model_validate(strategy.payload).max_loss if strategy else None
    phase = current_cycle(data_dir, today=today)["phase"]
    mix = getattr(CycleTargets.model_validate(targets.payload), phase) if targets and phase else None
    budget, _ = budget_view(repo, owner, quotes=quotes)
    rows, years = _rows(budget, mix), floor_view(data_dir, today=today)["years"]
    held = {r["id"]: Decimal(r["share"]) for r in rows} if rows and all(r["share"] is not None for r in rows) else None
    cells, index = _cells(data_dir), _index(data_dir)
    months = month_growths(data_dir, years, index)
    now, ok = _now(data_dir, cells), budget["status"] == "ok"
    cap, stocks = (Decimal(budget["budget"]), Decimal(budget["held_value"])) if ok else (None, Decimal(0))
    changes, _ = read_reasons(repo, owner)
    days = span_inputs(data_dir, index)
    bond = bond_points(data_dir)
    return {"versions": {k: r.version if r else 0 for k, r in stored.items()}, "phase": phase, "budget_status": budget["status"], "limit": format(limit.normalize(), "f") if limit is not None else None,
            "outlook": typed.model_dump(mode="json"), "held": _mix_view(held, typed, years, months, limit),
            "target": _mix_view({k: getattr(mix, k) / 100 for k in LAYERS} if mix else None, typed, years, months, limit),
            "index_fall": index_fall(index, first=years[0]["year"], last=years[-1]["year"]) if years else None,
            "deploy": {"plan": plan.model_dump() if plan else None, "now": now, "record": cell_record(cells, index), "from": cells[0]["date"].isoformat() if cells else None,
                       "cap": format(cap, "f") if ok else None, "held": format(stocks, "f") if ok else None,
                       "position": deploy_position(plan, now["cell"] if now else None, cap=cap, held=stocks)},
            "yield_rule": yield_rule(yield_months(data_dir), index), "yield_gap": {"now": gap_now(_pe(data_dir), bond), **gap_record(_pe(data_dir), yield_months(data_dir), index)},
            "quarter": {"now": quarter_of(today), "reviewed": reviewed(notes, changes, today=today), "bond": months_change(bond, today=today), "rows": rows,
                        "notes": notes[::-1], "changes": change_effects(changes, growth=lambda a, b: growth_between(a, b, **days), today=today)[::-1]}}


def cell_remind_run(repo, owner, *, data_dir: Path, today: date, send, request_id: str) -> dict:
    """Nhắc đổi ô P × Q: one note when the market has settled in another cell than the one last told, with the owner's own share for it; marked only once sent.
    Nothing without a plan, and the first cell met is kept without a word."""
    read = lambda key: read_version(repo, owner, *key, None)  # noqa: E731
    stored = read(DEPLOY)
    if stored is None:
        return {"due": 0, "sent": False}
    plan, record, now = DeployPlan.model_validate(stored.payload), read(TOLD), _now(data_dir, _cells(data_dir))
    old = record.payload.get("cell") if record else None
    step = cell_change(now, old)
    if step is None:
        return {"due": 0, "sent": False}
    if step == "tell":
        day, was, share = date.fromisoformat(now["since"]), getattr(plan, old), getattr(plan, now["cell"])
        moved = "vẫn như ô cũ" if share == was else f"ô cũ {was}%"
        lines = [f"P × Q đổi ô: {CELL_NAMES[old]} → {CELL_NAMES[now['cell']]}, từ {day:%d/%m/%Y} ({now['sessions']} phiên).",
                 f"• P/E VN-Index {now['pe']}, mức giữa 5 năm {now['median']}".replace(".", ","),
                 *(["• Từ 28/12/2026 HOSE có thêm 299 mã từ HNX, nên phần thanh khoản đang so hai phạm vi khác nhau."] if now["scope_change"] else []),
                 f"• Bạn đặt dùng {share}% hạn mức cổ phiếu ở ô này, {moved}.", "Mô tả thị trường, không phải khuyến nghị. Xem ở Kịch bản phân bổ."]
        if not send("\n".join(lines)):
            return {"due": 1, "sent": False}
    repo.write(owner, *TOLD, {"cell": now["cell"], "on": today.isoformat()}, expected_version=record.version if record else 0, request_id=request_id)
    return {"due": int(step == "tell"), "sent": step == "tell"}


def quarter_line(repo, owner, *, today: date) -> str | None:
    """For Cần để ý, once the owner has kept a note at least once: nobody is asked for something they never began."""
    record = read_version(repo, owner, *NOTES, None)
    notes = record.payload.get("entries", []) if record else []
    if not notes or reviewed(notes, read_reasons(repo, owner)[0], today=today):
        return None
    year, quarter = quarter_of(today).split("-Q")
    return f"Phiếu xem lại tỷ trọng quý {quarter}/{year} chưa ghi: giữ hay đổi, và vì sao."
