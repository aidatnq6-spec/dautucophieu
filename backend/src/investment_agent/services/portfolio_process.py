"""Quy trình danh mục (spec 2026-12-26): the year's return split, the chosen strategy against the ledger, and the eight steps, from one read of the books.
Personal data; never sent to a model."""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from investment_agent.domain.portfolio_strategy import Strategy, strategy_checks
from investment_agent.domain.process_steps import StepTerms, process_steps
from investment_agent.domain.return_sources import MarginDebts, fall, ledger_years, year_sources
from investment_agent.domain.time_weighted import performance
from investment_agent.market.series import SeriesStore
from investment_agent.repositories.personal import prefetch
from investment_agent.services.allocation_reasons import RECORD as REASONS
from investment_agent.services.floor import own_against_floor
from investment_agent.services.records import LedgerBook, read_version

LEDGER = ("ledger_events", "main")
DEBT, STRATEGY, STEPS = ("settings", "margin_debt"), ("settings", "strategy"), ("settings", "process_steps")
REMINDED = ("settings", "process_reminded")
FORECASTS, JOURNAL = ("settings", "forecasts"), ("journal", "main")
# step → records only the owner writes, so the day each was last saved is a day the step was worked on; records a nightly run also writes are left out
SAVED = {"goal": (("Hồ sơ tài chính", ("profile_versions", "main")), ("Khảo sát rủi ro", ("risk_versions", "main")), ("Chiến lược", STRATEGY),
                  ("Mục tiêu lớn", ("settings", "goal_timeline"))),
         "assets": (("Phân bổ mục tiêu theo chu kỳ", ("settings", "cycle_targets")), ("Vốn cho cổ phiếu", ("settings", "equity_budget")),
                    ("Lời kỳ vọng, lỗ tối đa", ("settings", "layer_outlook")), ("Kịch bản giải ngân", ("settings", "deploy_plan")), ("Phiếu quý", ("settings", "quarter_notes")),
                    ("Kịch bản VN-Index", ("settings", "index_zones"))),
         "structure": (("Rổ cổ phiếu", ("settings", "trade_baskets")), ("Ngưỡng tập trung", ("settings", "portfolio")),
                       ("Danh mục mẫu", ("settings", "model_portfolios"))),
         "orders": (("Quy trình đầu tư", ("settings", "idea_board")), ("Hai mức giá từng mã", ("settings", "price_actions"))),
         "rebalance": (("Sổ rủi ro", ("settings", "risk_book")), ("Ngưỡng giảm cả danh mục", ("settings", "fall_limit")))}
VN = ZoneInfo("Asia/Ho_Chi_Minh")
CHECKED_YEARS = 2


def _done(read, events: list) -> dict[str, list[tuple[str, date]]]:
    day, out = date.fromisoformat, {}
    for step, records in SAVED.items():
        out[step] = [(name, datetime.fromisoformat(r.created_at).astimezone(VN).date()) for name, key in records if (r := read(key))]
    entries = lambda key: (r.payload.get("entries", []) if (r := read(key)) else [])  # noqa: E731
    reasons = entries(REASONS)
    out["macro"] = [("Sổ dự báo", day(e["entered_on"])) for e in entries(FORECASTS)] + [("Lý do đổi tỷ trọng", day(e["on"])) for e in reasons]
    out["orders"] += [("Nhật ký mua", day(e["created_on"])) for e in entries(JOURNAL) if e["kind"] == "buy"]
    out["execute"] = [("Lệnh gần nhất trong sổ", e.effective_at) for e in events if e.type in ("buy", "sell")]
    out["rebalance"] += [("Xem lại lý do tỷ trọng", day(r["on"])) for e in reasons for r in e["reviews"]] + \
                       [("Đổi tỷ trọng mục tiêu", day(e["on"])) for e in reasons if any(c["before"] for c in e["changes"])]
    return out


def _steps(read, events: list, today: date) -> list[dict]:
    stored = read(STEPS)
    return process_steps(StepTerms.model_validate(stored.payload) if stored else StepTerms(), _done(read, events), today=today)


def process_remind_run(repo, owner, *, today: date, send, request_id: str) -> dict:
    """Nhắc bước quá hạn: one note naming the steps newly past their day, each told once for that day and marked only once sent. A step never done has no day to
    pass, so it is only on the page."""
    read = lambda key: read_version(repo, owner, *key, None)  # noqa: E731
    events = list(LedgerBook(read(LEDGER)).effective().events)
    record = read(REMINDED)
    told = dict(record.payload.get("due", {})) if record else {}
    due = [(i, s) for i, s in enumerate(_steps(read, events, today), 1) if s["status"] == "overdue" and told.get(s["id"]) != s["due"]]
    if not due:
        return {"due": 0, "sent": False}
    day = lambda iso: f"{date.fromisoformat(iso):%d/%m/%Y}"  # noqa: E731
    lines = [f"• {i}. {s['name']}: lần gần nhất {day(s['last'])}, hạn {day(s['due'])}" for i, s in due]
    if not send("\n".join(["Bảng 8 bước, quá hạn làm lại:", *lines, "Xem ở Quy trình danh mục."])):
        return {"due": len(due), "sent": False}
    repo.write(owner, *REMINDED, {"due": {**told, **{s["id"]: s["due"] for _, s in due}}}, expected_version=record.version if record else 0, request_id=request_id)
    return {"due": len(due), "sent": True}


def read_ledger(read, data_dir: Path | None, *, today: date) -> tuple[list, list[dict], dict[date, float]]:
    """(events, performance series, VN-Index closes) of the owner's ledger."""
    events = list(LedgerBook(read(LEDGER)).effective().events)
    closes, index = {}, {}
    if data_dir is not None:
        store = SeriesStore(Path(data_dir) / "trend-sources")
        closes = {s: {t.date(): v * 1000 for t, v in store.read(f"{s}-1d")} for s in {e.security_id for e in events if getattr(e, "security_id", None)}}
        index = {t.date(): v for t, v in store.read("VNINDEX-1d")}
    return events, performance(events, closes=closes, index=index, today=today)["series"], index


def process_view(repo, owner, *, data_dir: Path | None, today: date) -> dict:
    prefetch(getattr(repo, "authoritative", repo), owner, [LEDGER, DEBT, STEPS, FORECASTS, JOURNAL, REASONS, *(key for rows in SAVED.values() for _, key in rows)])
    read = lambda key: read_version(repo, owner, *key, None)  # noqa: E731
    events, series, index = read_ledger(read, data_dir, today=today)
    debt, chosen, steps = read(DEBT), read(STRATEGY), read(STEPS)
    debts = MarginDebts.model_validate(debt.payload).years if debt else {}
    years = [year_sources(events, series, year=y, today=today, debt=debts.get(y)) for y in ledger_years(events, today=today)]
    strategy = Strategy.model_validate(chosen.payload) if chosen else None
    rows = [{**y, "debt": "undeclared" if y["debt"] is None else "some" if Decimal(y["debt"]["average"]) else "none"} for y in years if y["reason"] is None][:CHECKED_YEARS]
    return {"versions": {k: r.version if r else 0 for k, r in (("debt", debt), ("strategy", chosen), ("steps", steps))}, "years": years,
            "strategy": strategy.model_dump(mode="json") if strategy else None, "checks": strategy_checks(strategy, rows, fall(series)) if strategy else [],
            "steps": _steps(read, events, today), "against_floor": own_against_floor(Path(data_dir), series, index, today=today) if data_dir is not None else []}
