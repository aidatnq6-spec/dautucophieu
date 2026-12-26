"""Các mã trùng nhau và beta danh mục (My Portfolio buổi 4): stored prices and the owner's holdings behind domain/portfolio_links. Personal data; never sent to a model."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.portfolio_links import moves, risk_figures, snapshot, twins_of
from investment_agent.domain.stock_groups import group_shares, stock_groups
from investment_agent.domain.turns import turns
from investment_agent.market.beta import BetaStore
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.leading import MacroStore
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.sector_closes import read_sectors
from investment_agent.market.series import SeriesStore
from investment_agent.services.portfolio_process import read_ledger
from investment_agent.services.records import read_version

CASH = "CASH"
LEVELS = ("settings", "price_actions")


class LinkError(ValueError):
    pass


def read_closes(data_dir: Path, symbols) -> dict[str, dict[str, float]]:
    """Adjusted closes from the long store, which holds every HOSE stock, else the watched one's."""
    long, series = PriceHistoryStore(Path(data_dir)), SeriesStore(Path(data_dir) / "trend-sources")
    closes = {}
    for s in symbols:
        try:
            rows = (long.read(s) or {}).get("closes") or []
        except (OSError, ValueError):
            rows = []
        closes[s] = {d: float(v) for d, v in rows} or {t.date().isoformat(): float(v) for t, v in series.read(f"{s}-1d")}
    return closes


def read_moves(data_dir: Path, symbols) -> dict:
    series = SeriesStore(Path(data_dir) / "trend-sources")
    return moves(read_closes(data_dir, symbols), {t.date().isoformat(): float(v) for t, v in series.read("VNINDEX-1d")})


def held_values(holdings: list[dict]) -> dict[str, Decimal | None]:
    return {h["security_id"]: None if h["market_value"] is None else Decimal(h["market_value"]) for h in holdings if h["quantity"] + h["pending_quantity"] > 0}


def _look(values: dict[str, Decimal], m: dict, data_dir: Path) -> dict:
    sectors, store = read_sectors(data_dir), FundamentalsStore(Path(data_dir) / "fundamentals")
    placed = {}
    for s in values:
        record = store.read(s) or {}
        placed[s] = stock_groups(record.get("annual") or {}, sector=sectors.get(s), quarters=record.get("quarters"))
    betas = {s: b["beta"] for s, b in BetaStore(data_dir).read().get("values", {}).items() if b.get("beta")}
    return {**snapshot(values, m, sectors=sectors, betas=betas), "groups": group_shares(placed, values), "kinds": {s: [g["id"] for g in p["groups"]] for s, p in placed.items()}}


def links_view(holdings: list[dict], data_dir: Path) -> dict:
    values = held_values(holdings)
    priced = {s: v for s, v in values.items() if v}
    return {**_look(priced, read_moves(data_dir, priced), data_dir), "unpriced": sorted(s for s, v in values.items() if not v)}


def read_levels(repo, owner) -> tuple[dict[str, dict], int]:
    record = read_version(repo, owner, *LEVELS, None)
    return (dict(record.payload.get("levels", {})), record.version) if record else ({}, 0)


def risk_cards(repo, owner, holdings: list[dict]) -> dict:
    """Hồ sơ rủi ro từng mã: today's price of each stock held and the owner's two levels for it, with what each means to do. A level reached is told; nothing is ordered."""
    levels, version = read_levels(repo, owner)
    rows = {}
    for h in holdings:
        n = h["quantity"] + h["pending_quantity"]
        if n <= 0:
            continue
        price, own = Decimal(h["market_value"]) / n if h["market_value"] is not None else None, levels.get(h["security_id"])
        hit = None if not own or price is None else "up" if own["up"] and price >= Decimal(own["up"]) else "down" if own["down"] and price <= Decimal(own["down"]) else None
        rows[h["security_id"]] = {"price": format(price.quantize(Decimal(1)), "f") if price is not None else None, "levels": own, "hit": hit}
    return {"version": version, "stocks": rows}


def turns_view(repo, owner, data_dir: Path, *, today: date) -> dict:
    """The long store first: a stock sold and no longer watched has its prices there."""
    events, _, index = read_ledger(lambda key: read_version(repo, owner, *key, None), data_dir, today=today)
    symbols = {e.security_id for e in events if getattr(e, "security_id", None)} | {p.security_id for e in events if e.type == "opening_balance" for p in e.positions}
    closes = {s: {date.fromisoformat(d): v * 1000 for d, v in c.items()} for s, c in read_closes(data_dir, symbols).items()}
    return turns(events, closes=closes, sessions=list(index), today=today)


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
