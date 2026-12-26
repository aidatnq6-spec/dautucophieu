"""Các mã trùng nhau và beta danh mục (My Portfolio buổi 4): stored prices and the owner's holdings behind domain/portfolio_links. Personal data; never sent to a model."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.portfolio_links import moves, risk_figures, snapshot, twins_of
from investment_agent.domain.stock_groups import group_shares, stock_groups
from investment_agent.market.beta import BetaStore
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.leading import MacroStore
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.sector_closes import read_sectors
from investment_agent.market.series import SeriesStore
from investment_agent.services.portfolio_process import read_ledger
from investment_agent.services.records import read_version

CASH = "CASH"


class LinkError(ValueError):
    pass


def read_moves(data_dir: Path, symbols) -> dict:
    """Adjusted closes from the long store, which holds every HOSE stock, else the watched one's."""
    long, series = PriceHistoryStore(Path(data_dir)), SeriesStore(Path(data_dir) / "trend-sources")
    closes = {}
    for s in symbols:
        try:
            rows = (long.read(s) or {}).get("closes") or []
        except (OSError, ValueError):
            rows = []
        closes[s] = {d: float(v) for d, v in rows} or {t.date().isoformat(): float(v) for t, v in series.read(f"{s}-1d")}
    return moves(closes, {t.date().isoformat(): float(v) for t, v in series.read("VNINDEX-1d")})


def held_values(holdings: list[dict]) -> dict[str, Decimal | None]:
    return {h["security_id"]: None if h["market_value"] is None else Decimal(h["market_value"]) for h in holdings if h["quantity"] + h["pending_quantity"] > 0}


def _look(values: dict[str, Decimal], m: dict, data_dir: Path) -> dict:
    sectors, store = read_sectors(data_dir), FundamentalsStore(Path(data_dir) / "fundamentals")
    placed = {}
    for s in values:
        record = store.read(s) or {}
        placed[s] = stock_groups(record.get("annual") or {}, sector=sectors.get(s), quarters=record.get("quarters"))
    betas = {s: b["beta"] for s, b in BetaStore(data_dir).read().get("values", {}).items() if b.get("beta")}
    return {**snapshot(values, m, sectors=sectors, betas=betas), "groups": group_shares(placed, values)}


def links_view(holdings: list[dict], data_dir: Path) -> dict:
    values = held_values(holdings)
    priced = {s: v for s, v in values.items() if v}
    return {**_look(priced, read_moves(data_dir, priced), data_dir), "unpriced": sorted(s for s, v in values.items() if not v)}


def what_if(holdings: list[dict], data_dir: Path, *, out: str, into: str, amount: Decimal) -> dict:
    """Money moved from one holding (or cash) to another (or cash). Nothing is recorded or ordered."""
    before = {s: v for s, v in held_values(holdings).items() if v}
    if out == into:
        raise LinkError("Chọn hai bên khác nhau.")
    after = dict(before)
    if out != CASH:
        if amount > before.get(out, Decimal(0)):
            raise LinkError(f"Bạn không nắm đủ {out} ở số tiền này.")
        after[out] -= amount
        if not after[out]:
            del after[out]
    if into != CASH:
        after[into] = after.get(into, Decimal(0)) + amount
    m = read_moves(data_dir, {*before, *after})
    if into != CASH and not m["stocks"].get(into):
        raise LinkError(f"Chưa có giá của {into} trong kho.")
    return {"before": _look(before, m, data_dir), "after": _look(after, m, data_dir), "twins": twins_of(into, [s for s in after if s != into], m) if into != CASH else []}


def twins_before_buy(symbol: str, holdings: list[dict], data_dir: Path) -> list[dict]:
    held = [s for s in held_values(holdings) if s != symbol]
    return twins_of(symbol, held, read_moves(data_dir, [symbol, *held])) if held else []


def risk_view(repo, owner, data_dir: Path, *, today: date) -> dict:
    _, series, _ = read_ledger(lambda key: read_version(repo, owner, *key, None), data_dir, today=today)
    rates = MacroStore(Path(data_dir)).read("deposit_12m")
    return risk_figures(series, rf=Decimal(rates[-1]["value"]) / 100 if rates else None)
