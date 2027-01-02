import time
from datetime import datetime, timezone
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from investment_agent.market.view import EmptyMarket
from investment_agent.repositories.personal import ReadPlan, prefetch, read_scope

from .auth import InternalAuthSettings, InternalAuthenticator, Unauthorized, require_owner
from .routes.buy_check import router as buy_check_router
from .routes.usage import router as usage_router
from .routes.history_stats import router as history_stats_router
from .routes.concentration import router as concentration_router
from .routes.contributions import router as contributions_router
from .routes.plan_review import router as plan_review_router
from .routes.year_end import router as year_end_router
from .routes.corporate import router as corporate_router
from .routes.accumulation import router as accumulation_router
from .routes.cashflow import router as cashflow_router
from .routes.earnings import router as earnings_router
from .routes.balance import router as balance_router
from .routes.sectors import router as sectors_router
from .routes.reaction import router as reaction_router
from .routes.projects import router as projects_router
from .routes.fixed_asset_notes import router as fixed_asset_notes_router
from .routes.funds import router as funds_router
from .routes.weekly_brief import router as weekly_brief_router
from .routes.asset_views import router as asset_views_router
from .routes.asset_tiers import router as asset_tiers_router
from .routes.forecast_book import router as forecast_book_router
from .routes.idea_board import router as idea_board_router
from .routes.buy_plan import router as buy_plan_router
from .routes.thesis_model import router as thesis_model_router
from .routes.cycle_targets import router as cycle_targets_router
from .routes.money_purposes import router as money_purposes_router
from .routes.deposit_book import router as deposit_book_router
from .routes.goal_timeline import router as goal_timeline_router
from .routes.property_book import router as property_book_router
from .routes.rental_book import router as rental_book_router
from .routes.drawdown import router as drawdown_router
from .routes.giveback import router as giveback_router
from .routes.baskets import router as baskets_router
from .routes.equity_budget import router as equity_budget_router
from .routes.events import router as events_router
from .routes.fairvalue import router as fairvalue_router
from .routes.glance import router as glance_router
from .routes.intangibles import router as intangibles_router
from .routes.annual_plans import router as annual_plans_router
from .routes.quarter_forecast import router as quarter_forecast_router
from .routes.operating import router as operating_router
from .routes.bank_figures import router as bank_figures_router
from .routes.journal import router as journal_router
from .routes.journal_repeats import router as journal_repeats_router
from .routes.financial_level import router as financial_level_router
from .routes.household_stress import router as household_stress_router
from .routes.passive_income import router as passive_income_router
from .routes.performance import router as performance_router
from .routes.insights import router as insights_router
from .routes.health import router as health_router
from .routes.hindsight import router as hindsight_router
from .routes.profile import router as profile_router
from .routes.ledger import router as ledger_router
from .routes.macro import router as macro_router
from .routes.trend import router as trend_router
from .routes.notifications import router as notifications_router
from .routes.speech import router as speech_router
from .routes.jobs import router as jobs_router
from .routes.overview import router as overview_router
from .routes.reports import router as reports_router
from .routes.risk import router as risk_router
from .routes.screener import router as screener_router
from .routes.settings import router as settings_router
from .routes.stock import router as stock_router
from .routes.stress import router as stress_router
from .routes.theses import router as theses_router
from .routes.value_chains import router as value_chains_router
from .routes.cash_rank import router as cash_rank_router
from .routes.related_receivables import router as related_receivables_router
from .routes.esop import router as esop_router
from .routes.five_forces import router as five_forces_router
from .routes.indirect_notes import router as indirect_notes_router
from .routes.segments import router as segments_router
from .routes.balance_sheet import router as balance_sheet_router
from .routes.commitment_book import router as commitment_book_router
from .routes.ai_docs import router as ai_docs_router
from .routes.universe import router as universe_router
from .routes.early_lights import router as early_lights_router
from .routes.system_health import router as system_health_router
from .routes.valuation_assumptions import router as valuation_router
from .routes.watchlist import router as watchlist_router
from .routes.wealth_check import router as wealth_check_router
from .routes.closed_loop import router as closed_loop_router
from .routes.allocation_plan import router as allocation_plan_router
from .routes.monthly_check import router as monthly_check_router
from .routes.portfolio_guard import router as portfolio_guard_router
from .routes.process import router as process_router
from .routes.risk_book import router as risk_book_router
from .routes.phase_stocks import router as phase_stocks_router
from .routes.stock_groups import router as stock_groups_router
from .routes.portfolio_links import router as portfolio_links_router
from .routes.buy_context import router as buy_context_router
from .routes.index_zones import router as index_zones_router
from .routes.model_portfolios import router as model_portfolios_router
from .routes.dividend_deposit import router as dividend_deposit_router
from .routes.retirement_gap import router as retirement_gap_router
from .routes.return_hurdle import router as return_hurdle_router
from .routes.wealth_plan import router as wealth_plan_router


UPLOAD_PATH, UPLOAD_LIMIT = "/internal/cashflow/import", 9_000_000  # a spending workbook with pictures, sent as base64


def create_app(settings: InternalAuthSettings | None = None, *, clock: Callable[[], float] = time.time, personal_repository=None,
               market=None, jobs=None, outbox=None, telegram=None, deliveries=None, data_dir=None) -> FastAPI:
    """personal_repository None keeps personal routes fail-closed (503)."""
    authenticator = InternalAuthenticator(settings or InternalAuthSettings.from_env(), clock)
    read_plan = ReadPlan()  # per app: which records each GET path read last time
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.clock, app.state.personal_repository = clock, personal_repository
    app.state.market = market or EmptyMarket()  # no licensed market source is connected yet
    app.state.jobs, app.state.outbox = jobs, outbox  # both required for report jobs
    from investment_agent.services.speech import Ears
    app.state.ears = Ears()  # starts nothing until someone speaks
    app.state.telegram, app.state.deliveries = telegram, deliveries  # sender holds the bot token; None = not configured
    app.state.data_dir = data_dir  # market-symbols.txt and index-groups.json for the watchlist
    app.state.accepted_jobs = {}  # accepted request id -> job id (None when another worker held the lease)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, exc: RequestValidationError):
        # Field locations only: validation details echo submitted personal amounts.
        fields = sorted({".".join(str(part) for part in error["loc"][1:]) for error in exc.errors()})
        return JSONResponse({"code": "invalid_request", "message": "Dữ liệu gửi lên không hợp lệ.", "fields": fields}, status_code=422)

    @app.middleware("http")
    async def authenticated_boundary(request: Request, call_next):
        started = time.perf_counter()
        response = await _authenticated(request, call_next)
        _note_if_slow(request, response.status_code, time.perf_counter() - started)
        return response

    def _note_if_slow(request: Request, status: int, seconds: float) -> None:
        """Sử dụng phần mềm: a request over the threshold is kept, its path masked (services.usage); never the usage page itself."""
        from investment_agent.services import usage
        data_dir = getattr(app.state, "data_dir", None)
        if data_dir is None or seconds < usage.SLOW_SECONDS or request.url.path == "/health" or request.url.path.startswith("/internal/usage"):
            return
        try:
            usage.record_slow(data_dir, method=request.method, path=request.url.path, seconds=seconds, status=status,
                              at=datetime.now(timezone.utc))
        except OSError:
            pass  # a note that cannot be written must not fail the request

    async def _authenticated(request: Request, call_next):
        try:
            if request.url.path != "/health" or request.method != "GET":
                body = await request.body()
                if len(body) > (UPLOAD_LIMIT if request.url.path == UPLOAD_PATH else 1_048_576):
                    return JSONResponse({"code": "request_too_large", "message": "Yêu cầu quá lớn."}, status_code=413, headers={"Cache-Control": "no-store"})
                request.state.owner = authenticator.verify(request, body)
            with read_scope():  # each personal record is read from Firestore at most once per request
                owner = getattr(request.state, "owner", None)
                repo = getattr(app.state, "personal_repository", None)
                plan_key = request.url.path if request.method == "GET" and owner is not None and repo is not None else None
                if plan_key and (records := read_plan.records(plan_key)):
                    # What this page read last time, in one batch before the route asks for it (off the event loop).
                    from starlette.concurrency import run_in_threadpool
                    await run_in_threadpool(prefetch, getattr(repo, "authoritative", repo), owner, list(records))
                response = await call_next(request)
                if plan_key and response.status_code == 200:
                    read_plan.learn(plan_key, owner.uid)
        except Unauthorized:
            response = JSONResponse({"code": "unauthorized", "message": "Yêu cầu nội bộ không hợp lệ."}, status_code=401)
        response.headers["Cache-Control"] = "no-store"
        return response

    app.include_router(health_router)
    app.include_router(profile_router)
    app.include_router(risk_router)
    app.include_router(ledger_router)
    app.include_router(universe_router)
    app.include_router(valuation_router)
    app.include_router(overview_router)
    app.include_router(jobs_router)
    app.include_router(reports_router)
    app.include_router(theses_router)
    app.include_router(hindsight_router)
    app.include_router(corporate_router)
    app.include_router(screener_router)
    app.include_router(stress_router)
    app.include_router(notifications_router)
    app.include_router(speech_router)  # Nghe giọng nói trên máy (02/01/2027)
    app.include_router(settings_router)
    app.include_router(watchlist_router)
    app.include_router(stock_router)
    app.include_router(value_chains_router)
    app.include_router(cash_rank_router)
    app.include_router(related_receivables_router)
    app.include_router(esop_router)  # Sổ ESOP nhập tay (13/12/2026)
    app.include_router(five_forces_router)  # Chấm điểm 5 áp lực cạnh tranh (14/12/2026)
    app.include_router(indirect_notes_router)
    app.include_router(segments_router)  # Thuyết minh Báo cáo bộ phận (21/12/2026)
    app.include_router(balance_sheet_router)  # Bảng cân đối rút gọn (21/12/2026)
    app.include_router(commitment_book_router)
    app.include_router(ai_docs_router)
    app.include_router(macro_router)
    app.include_router(trend_router)
    app.include_router(fairvalue_router)
    app.include_router(events_router)
    app.include_router(journal_router)
    app.include_router(journal_repeats_router)
    app.include_router(equity_budget_router)
    app.include_router(deposit_book_router)
    app.include_router(cycle_targets_router)
    app.include_router(phase_stocks_router)
    app.include_router(stock_groups_router)
    app.include_router(portfolio_links_router)
    app.include_router(buy_context_router)
    app.include_router(index_zones_router)
    app.include_router(model_portfolios_router)
    app.include_router(dividend_deposit_router)
    app.include_router(retirement_gap_router)
    app.include_router(accumulation_router)
    app.include_router(cashflow_router)
    app.include_router(earnings_router)
    app.include_router(balance_router)
    app.include_router(sectors_router)
    app.include_router(reaction_router)
    app.include_router(projects_router)
    app.include_router(fixed_asset_notes_router)
    app.include_router(funds_router)
    app.include_router(weekly_brief_router)
    app.include_router(asset_views_router)
    app.include_router(asset_tiers_router)
    app.include_router(forecast_book_router)
    app.include_router(idea_board_router)
    app.include_router(buy_plan_router)
    app.include_router(thesis_model_router)
    app.include_router(money_purposes_router)
    app.include_router(property_book_router)
    app.include_router(goal_timeline_router)
    app.include_router(rental_book_router)
    app.include_router(glance_router)
    app.include_router(drawdown_router)
    app.include_router(giveback_router)
    app.include_router(baskets_router)
    app.include_router(buy_check_router)
    app.include_router(wealth_check_router)
    app.include_router(wealth_plan_router)
    app.include_router(contributions_router)
    app.include_router(year_end_router)
    app.include_router(plan_review_router)
    app.include_router(closed_loop_router)
    app.include_router(monthly_check_router)
    app.include_router(portfolio_guard_router)
    app.include_router(process_router)
    app.include_router(risk_book_router)
    app.include_router(allocation_plan_router)
    app.include_router(passive_income_router)
    app.include_router(financial_level_router)
    app.include_router(household_stress_router)
    app.include_router(intangibles_router)
    app.include_router(bank_figures_router)
    app.include_router(system_health_router)
    app.include_router(early_lights_router)
    app.include_router(annual_plans_router)
    app.include_router(quarter_forecast_router)
    app.include_router(operating_router)
    app.include_router(performance_router)
    app.include_router(return_hurdle_router)
    app.include_router(concentration_router)
    app.include_router(insights_router)
    app.include_router(usage_router)
    app.include_router(history_stats_router)

    @app.get("/internal/identity")
    def identity(request: Request):
        owner = require_owner(request)
        return {"uid": owner.uid, "role": owner.role, "correlation_id": owner.correlation_id}

    return app


if __name__ == "__main__":
    import os
    from pathlib import Path

    import httpx
    import uvicorn

    from investment_agent import net_retry
    from investment_agent.jobs.runner import JobStore
    from investment_agent.notifications.outbox import DeliveryStore
    from investment_agent.notifications.telegram import TelegramSender
    from investment_agent.repositories.firestore import personal_repository_from_env
    from investment_agent.repositories.personal import RepositoryUnavailable
    from investment_agent.settings import Settings

    net_retry.install("api")
    try:
        repository = personal_repository_from_env()
    except RepositoryUnavailable:
        repository = None  # Personal routes answer 503 until Firebase Admin is configured.
    data_dir = Path(os.environ.get("INVESTMENT_DATA_DIR", "data")).resolve()
    from datetime import datetime

    from investment_agent.cli import load_calendar
    from investment_agent.market.prices import PriceStore
    from investment_agent.market.view import StoreMarket
    from zoneinfo import ZoneInfo

    from investment_agent.domain.pinned import CONFIG_DIR
    hanoi_today = lambda: datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()  # noqa: E731
    calendar_path = CONFIG_DIR / f"trading-calendar-hose-{hanoi_today().year}.json"
    market = None  # EmptyMarket unless prices were synced and this year's calendar exists
    if (data_dir / "prices").exists() and calendar_path.exists():
        market = StoreMarket(PriceStore(data_dir), load_calendar(calendar_path), today=hanoi_today)
    deliveries = DeliveryStore(data_dir / "deliveries.sqlite")  # also the report outbox
    token = Settings.from_env().telegram_bot_token
    try:  # open the main pages once the app is up, and keep the Firestore connection open (best effort)
        from .auth import InternalAuthSettings
        from .warmup import start as start_warmup
        start_warmup(InternalAuthSettings.from_env(), repository, data_dir=data_dir)
    except ValueError:
        pass  # internal secrets missing: the routes refuse every request anyway
    uvicorn.run(create_app(personal_repository=repository, market=market, jobs=JobStore(data_dir / "jobs.sqlite"), outbox=deliveries,
                           deliveries=deliveries, data_dir=data_dir,
                           telegram=TelegramSender(token, client=httpx.Client()) if token else None),
                host="127.0.0.1", port=8000, workers=1, access_log=False, proxy_headers=False)
