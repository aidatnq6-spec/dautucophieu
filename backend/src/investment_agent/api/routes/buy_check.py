"""Kiểm tra trước khi mua (shown in the trade form before saving a buy): concentration and the asset pyramid after the buy, and a
three-month run-up, a week far above its 10-week average or a burst session in the last 15; the room between the old high and low, and where a stop could stand (Điểm dừng lỗ). Path parameters only: the web proxy signs and forwards the path, not a query string."""

from decimal import Decimal, InvalidOperation
from pathlib import Path

from fastapi import APIRouter, Request

from investment_agent.domain.asset_pyramid import asset_pyramid
from investment_agent.domain.average_down import buying_down
from investment_agent.domain.buy_check import burst, buy_flags, far_week, three_month_change
from investment_agent.domain.price_room import price_room
from investment_agent.domain.stop_levels import stop_levels
from investment_agent.domain.top_depth import top_now
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services import flow_board
from investment_agent.services.deposit_book import book_quotes
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.overview import compose_overview
from investment_agent.services.portfolio_links import twins_before_buy
from investment_agent.services.records import LedgerBook, read_version
from investment_agent.services.theses import read_theses
from investment_agent.services.weekly_brief import VN

from ..auth import require_owner
from .common import error, now, unavailable
from .concentration import concentration_view

router = APIRouter(prefix="/internal")
FOMO = "0.30"  # +30% in about three months


@router.get("/buy-check/{symbol}/{amount}")
def buy_check(request: Request, symbol: str, amount: str):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    symbol = symbol.strip().upper()
    if not symbol.isalnum() or len(symbol) > 10:
        return error(422, "invalid_symbol", "Mã không hợp lệ.")
    try:
        cost = Decimal(amount)
    except InvalidOperation:
        return error(422, "invalid_amount", "Số tiền không hợp lệ.")
    if not cost.is_finite() or cost <= 0:
        return error(422, "invalid_amount", "Số tiền phải lớn hơn 0.")
    after = concentration_view(request, symbol, format(cost, "f"))
    if not isinstance(after, dict):
        return after  # repository unavailable or invalid input, already a response
    ticker = sector = None
    if after.get("status") == "ok":
        ticker = next((t for t in after["tickers"] if t["symbol"] == symbol), None)
        name = ticker["sector"] if ticker else None
        sector = next((s for s in after["sectors"] if s["sector"] == name and len(s["symbols"]) > 1), None)
    try:
        budget, _ = budget_view(repo, owner, quotes=book_quotes(request.app.state.data_dir, request.app.state.market))
    except RepositoryUnavailable:
        return unavailable()
    warnings, stocks_over = [], False
    if budget.get("status") == "ok" and budget.get("pyramid"):
        amounts = {l["id"]: Decimal(l["amount"]) for l in budget["pyramid"]["layers"]}
        amounts["stocks"] += cost
        amounts["cash"] = amounts.get("cash", Decimal(0)) - cost  # paid from the account's cash
        later = asset_pyramid(amounts, deductions=Decimal(budget["deductions"]), stock_ratio=Decimal(budget["ratio"]))
        warnings = later["warnings"]
        stocks_over = any(l["id"] == "stocks" and l["status"] == "over" for l in later["layers"])
    data_dir = request.app.state.data_dir
    points = SeriesStore(Path(data_dir) / "trend-sources").read(f"{symbol}-1d") if data_dir is not None else []
    momentum = three_month_change(points)
    store = getattr(request.app.state.market, "store", None)
    bars = flow_board.stored_bars(Path(data_dir), store)(symbol) if data_dir is not None else []
    # bars older than the last stored close would call an old session a recent one
    seen = burst(bars if bars and points and bars[-1][0] >= points[-1][0].date() else [])
    try:
        events = list(LedgerBook(read_version(repo, owner, "ledger_events", "main", None)).effective().events)
        down = buying_down(events, symbol, points=[(t.date(), v) for t, v in points], theses=read_theses(repo, owner)[0], today=now(request).astimezone(VN).date())
        holdings = compose_overview(repo, owner, request.app.state.market, now(request))["holdings"]
        twins = twins_before_buy(symbol, holdings, Path(data_dir)) if data_dir is not None else []
    except RepositoryUnavailable:
        return unavailable()
    mine = next((h for h in holdings if h["security_id"] == symbol and h["quantity"] > 0 and h["average_cost"]), None)
    flags = buy_flags(ticker=ticker, sector=sector, limit=after.get("limit", "0.25"), pyramid_warnings=warnings, stocks_over=stocks_over,
                      momentum=momentum, fomo=FOMO, down=down, twins=twins, burst=seen,
                      far=far_week(points, now(request).astimezone(VN)))
    kept = (PriceHistoryStore(Path(data_dir)).read(symbol) or {}).get("closes") or [] if data_dir is not None else []
    closes = [(d, float(c)) for d, c in kept if float(c) > 0]
    stop, room = stop_levels(closes, bars, cost), price_room(closes, cost)
    if room:
        flags += [{"kind": kind} for kind, on in (("narrow_room", room["narrow"]), ("near_low", room["near_low"])) if on]
    return {"symbol": symbol, "amount": format(cost, "f"), "flags": flags, "stop": stop, "room": room, "top": top_now(closes),
            "held": {"quantity": mine["quantity"], "average_cost": mine["average_cost"]} if mine else None, "momentum": momentum, "burst": seen["status"], "basis": after.get("basis")}
