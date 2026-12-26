"""Kịch bản VN-Index (My Portfolio buổi 5): the owner's bands behind domain/index_zones, the reminder when the index settles in another, and what high and low beta stocks did
after past falls. Personal data; never sent to a model."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.deploy_scenario import share_position
from investment_agent.domain.index_zones import AFTER, IndexPlan, beta_after_falls, zone_change, zones_view
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore
from investment_agent.market.watchlist import load_watchlist
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.portfolio_links import held_values, links_view
from investment_agent.services.records import read_version

PLAN, TOLD = ("settings", "index_zones"), ("settings", "index_zone_told")
YEAR = 250


def index_closes(data_dir: Path) -> dict[date, float]:
    return {t.date(): float(v) for t, v in SeriesStore(Path(data_dir) / "trend-sources").read("VNINDEX-1d")}


def _points(value: str) -> str:
    whole, _, rest = value.partition(".")
    return f"{int(whole):,}".replace(",", ".") + (f",{rest}" if rest.strip("0") else "")


def _edges(row) -> str:
    low, high = row["floor"], row["ceiling"]
    return f"từ {_points(low)} trở lên" if high is None else f"dưới {_points(high)}" if low is None else f"từ {_points(low)} đến dưới {_points(high)}"


def index_view(repo, owner, *, data_dir: Path, quotes: dict, holdings: list[dict]) -> dict:
    stored, closes = read_version(repo, owner, *PLAN, None), index_closes(data_dir)
    plan = IndexPlan.model_validate(stored.payload) if stored else None
    links, budget = links_view(holdings, data_dir), budget_view(repo, owner, quotes=quotes)[0]
    beta = links["beta"]["portfolio"]
    held = sum((v for v in held_values(holdings).values() if v), Decimal(0))
    days = sorted(closes)
    view = zones_view(plan, closes, beta=Decimal(beta) if beta else None, held=held) if plan else None
    cap = Decimal(budget["budget"]) if budget["status"] == "ok" else None
    position = share_position(plan.zones[view["now"]["zone"]].stocks, cap=cap, held=Decimal(budget["held_value"])) if view and view["now"] and cap is not None else None
    return {"version": stored.version if stored else 0, "plan": plan.model_dump(mode="json") if plan else None, "view": view, "position": position, "budget_status": budget["status"],
            "cap": format(cap, "f") if cap is not None else None, "beta": beta, "beta_missing": links["beta"]["missing"], "held": format(held.quantize(Decimal(1)), "f"), "unpriced": links["unpriced"],
            "index": {"date": days[-1].isoformat(), "value": f"{closes[days[-1]]:.2f}", "peak": f"{max(closes[d] for d in days[-YEAR:]):.2f}"} if days else None}


def falls_view(data_dir: Path) -> dict:
    """Over today's VN100, so stocks since dropped from it are not in: the caption says so."""
    members, store = load_watchlist(data_dir).groups.get("VN100") or (), PriceHistoryStore(Path(data_dir))
    stocks = {}
    for s in members:
        try:
            rows = (store.read(s) or {}).get("closes") or []
        except (OSError, ValueError):
            rows = []
        if rows:
            stocks[s] = {d: float(v) for d, v in rows}
    return {"after": AFTER, "stocks": len(stocks), "rows": beta_after_falls(stocks, {d.isoformat(): v for d, v in index_closes(data_dir).items()})}


def zone_remind_run(repo, owner, *, data_dir: Path, send, request_id: str) -> dict:
    """One note when VN-Index has closed three sessions in another band than the one last told; marked only once sent. The first band met is kept without a word."""
    stored = read_version(repo, owner, *PLAN, None)
    if stored is None:
        return {"due": 0, "sent": False}
    plan, record = IndexPlan.model_validate(stored.payload), read_version(repo, owner, *TOLD, None)
    told = record.payload if record else None
    view = zones_view(plan, index_closes(data_dir), beta=None, held=Decimal(0))
    now, step = view["now"], zone_change(plan, view["now"], told)
    if step is None:
        return {"due": 0, "sent": False}
    if step == "tell":
        row, old = view["rows"][now["zone"]], view["rows"][told["zone"]]
        moved = "vẫn như vùng cũ" if row["stocks"] == old["stocks"] else f"vùng cũ {old['stocks']}%"
        lines = [f"VN-Index sang vùng khác: {_points(now['value'])} điểm, {_edges(row)} ({now['sessions']} phiên, từ {date.fromisoformat(now['since']):%d/%m/%Y}).",
                 f"• Bạn đặt dùng {row['stocks']}% hạn mức cổ phiếu ở vùng này, {moved}.", *([f"• Lý do bạn ghi: {row['reason']}"] if row["reason"] else []),
                 "Kịch bản do bạn đặt, không phải khuyến nghị. Xem ở Kịch bản phân bổ."]
        if not send("\n".join(lines)):
            return {"due": 1, "sent": False}
    repo.write(owner, *TOLD, {"key": plan.key(), "zone": now["zone"], "on": now["date"]}, expected_version=record.version if record else 0, request_id=request_id)
    return {"due": int(step == "tell"), "sent": step == "tell"}
