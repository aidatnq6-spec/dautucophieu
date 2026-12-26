"""Quản trị rủi ro cả danh mục (My Portfolio buổi 6): the owner's holdings, cash and ledger behind domain/restructure and domain/fall_watch, and the note when the account falls past
its limit. Personal data; never sent to a model."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.fall_watch import LIMIT, FallLimit, account_fall, flat_run, index_falls, turned_over
from investment_agent.domain.ledger import replay
from investment_agent.domain.market_rules import load_market_rules
from investment_agent.domain.portfolio_links import moves, snapshot
from investment_agent.domain.restructure import LONG, restructure
from investment_agent.market.beta import BetaStore
from investment_agent.market.sector_closes import read_sectors
from investment_agent.services.index_zones import index_closes
from investment_agent.services.portfolio_links import LinkError, held_values, read_closes, read_moves
from investment_agent.services.portfolio_process import read_ledger
from investment_agent.services.records import read_version, trading_settings

FALL, TOLD = ("settings", "fall_limit"), ("settings", "fall_told")


def _betas(data_dir: Path) -> dict[str, str]:
    return {s: b["beta"] for s, b in BetaStore(data_dir).read().get("values", {}).items() if b.get("beta")}


def plan_view(repo, owner, data_dir: Path, *, holdings: list[dict], cash: Decimal, targets: dict[str, Decimal]) -> dict:
    values = held_values(holdings)
    if unpriced := sorted(s for s, v in values.items() if not v):
        raise LinkError(f"Chưa có giá của {', '.join(unpriced)} nên chưa tính được cả danh mục.")
    if not values:
        raise LinkError("Chưa có cổ phiếu nào để tái cơ cấu.")
    names, index = {*values, *targets}, {d.isoformat(): v for d, v in index_closes(data_dir).items()}
    m = moves(read_closes(data_dir, names), index, window=LONG)
    if unknown := sorted(s for s in targets if not m["stocks"].get(s)):
        raise LinkError(f"Chưa có giá của {', '.join(unknown)} trong kho.")
    trading = trading_settings(repo, owner)
    out = restructure(values, max(cash, Decimal(0)), targets, m, sectors=read_sectors(data_dir), betas=_betas(data_dir), fee=trading.fee_rate if trading else None, tax=load_market_rules().sell_tax_rate)
    return {**out, "cash_negative": cash < 0}


def read_limit(repo, owner) -> tuple[Decimal, int]:
    record = read_version(repo, owner, *FALL, None)
    return (FallLimit.model_validate(record.payload).limit, record.version) if record else (LIMIT, 0)


def _account_beta(events: list, data_dir: Path) -> Decimal | None:
    """Of the whole account at the last stored closes, its cash counted as not moving."""
    state = replay(events)
    held = {p.security_id: p.quantity + p.pending_quantity for p in state.positions if p.quantity + p.pending_quantity > 0}
    closes = read_closes(data_dir, held)
    if any(not c for c in closes.values()):
        return None
    values = {s: Decimal(repr(closes[s][max(closes[s])])) * 1000 * n for s, n in held.items()}
    if not values:
        return Decimal(0)
    stocks = sum(values.values(), Decimal(0))
    beta = snapshot(values, read_moves(data_dir, held), sectors={}, betas=_betas(data_dir))["beta"]["portfolio"]
    return Decimal(beta) * stocks / (stocks + max(Decimal(state.cash), Decimal(0))) if beta else None


def fall_view(repo, owner, data_dir: Path, *, today: date) -> dict:
    limit, version = read_limit(repo, owner)
    events, series, _ = read_ledger(lambda key: read_version(repo, owner, *key, None), data_dir, today=today)
    return {"version": version, "limit": format(limit.normalize(), "f"), "account": account_fall(series, limit=limit, beta=_account_beta(events, data_dir) if series else None),
            "index": index_falls(index_closes(data_dir), limit=limit)}


def _pct(v: str) -> str:
    return f"{abs(Decimal(v)) * 100:.1f}%".replace(".", ",")


def fall_remind_run(repo, owner, *, data_dir: Path, today: date, send, request_id: str) -> dict:
    """One note for each peak and limit once the account stands that far under it; marked only once sent."""
    view = fall_view(repo, owner, data_dir, today=today)
    account = view["account"]
    if not account or not account["hit"]:
        return {"due": 0, "sent": False}
    record, key = read_version(repo, owner, *TOLD, None), f"{account['peak']}|{view['limit']}"
    if record and record.payload.get("key") == key:
        return {"due": 0, "sent": False}
    sign = lambda v: ("giảm " if Decimal(v) < 0 else "tăng ") + _pct(v)  # noqa: E731
    lines = [f"Cả danh mục đã giảm {_pct(account['change'])} từ đỉnh {date.fromisoformat(account['peak']):%d/%m/%Y}, qua ngưỡng {view['limit'].replace('.', ',')}% bạn đặt. VN-Index cùng thời gian {sign(account['index'])}."]
    if account["market_part"] is not None:
        lines.append(f"• Theo beta hiện nay, thị trường giải thích phần {sign(account['market_part'])}; phần còn lại do mã bạn chọn và các lần mua bán: {sign(account['own_part'])}.")
    if (past := view["index"])["judged"]:
        lines.append(f"• VN-Index giảm chừng đó từ đỉnh một năm {past['judged']} lần trước đây; sau 120 phiên cao hơn ở {past['higher']} lần, lần xấu nhất {sign(past['worst'])}.")
    if not send("\n".join([*lines, "Đây là lúc xem lại luận điểm từng mã, không phải khuyến nghị bán. Xem ở Danh mục."])):
        return {"due": 1, "sent": False}
    repo.write(owner, *TOLD, {"key": key, "on": today.isoformat()}, expected_version=record.version if record else 0, request_id=request_id)
    return {"due": 1, "sent": True}


def sideways_view(repo, owner, data_dir: Path, *, today: date) -> dict:
    events, series, _ = read_ledger(lambda key: read_version(repo, owner, *key, None), data_dir, today=today)
    run = flat_run(index_closes(data_dir))
    return {"run": run, "turnover": turned_over(events, series, since=date.fromisoformat(run["from"])) if run else None}
