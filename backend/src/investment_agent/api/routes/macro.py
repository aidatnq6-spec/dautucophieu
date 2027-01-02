"""Leading macro indicators: automatic values from free feeds plus the owner's entries."""

import calendar
from datetime import date as Day
from datetime import timedelta
from datetime import date
from pathlib import Path
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.models import ContractModel
from investment_agent.domain.macro_chain import RATES, macro_chain
from investment_agent.domain.ledger import replay
from investment_agent.domain.liquidity import TERMS, central_view, interbank_view, omo_view
from investment_agent.domain.macro_extras import MAX_EVENTS, EventError, events_view, rate_spread, term_spread
from investment_agent.market.omo import OmoStore
from investment_agent.market.sectors import load_sectors
from investment_agent.services.macro_events import RECORD as EVENTS_RECORD, merge_events, read_events
from investment_agent.domain.rate_cycle import US, VIETNAM, rate_cycle
from investment_agent.domain.sensitivity import SPANS, exposure, sensitivity
from investment_agent.market.leading import MacroStore, load_indicators, macro_rows
from investment_agent.market.series import SeriesStore
from investment_agent.market.watchlist import load_watchlist
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.records import LedgerBook, read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal/macro")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


def _is_session(day) -> bool:
    from investment_agent.market.sessions import is_session
    return is_session(day)


class ManualObservation(ContractModel):
    date: Day | None = None  # a daily figure: its day (Day: the date type, as the field takes its name)
    month: str | None = Field(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")  # a monthly figure: its month, kept at the month's end
    value: str = Field(min_length=1, max_length=32)
    source_url: str | None = Field(default=None, max_length=500, pattern=r"^https?://\S+$")


def _store(request: Request) -> MacroStore | None:
    data_dir = request.app.state.data_dir
    return MacroStore(data_dir) if data_dir is not None else None


@router.get("")
def macro(request: Request):
    require_owner(request)
    store = _store(request)
    if request.app.state.personal_repository is None or store is None:
        return unavailable()
    today = now(request).astimezone(VN).date()
    return {"as_of": today.isoformat(), "rows": macro_rows(load_indicators(), store, today=today)}


@router.get("/cycle")
def cycle(request: Request):
    """Mốc chu kỳ lãi suất: six-month direction of Vietnam's rates, or the US as a labelled reference until six months are stored."""
    require_owner(request)
    store = _store(request)
    if store is None:
        return unavailable()
    series = {i: [(date.fromisoformat(o["date"]), o["value"]) for o in store.read(i)] for i in (*VIETNAM, *US)}
    return rate_cycle(series, today=now(request).astimezone(VN).date())


@router.get("/phase")
def phase(request: Request):
    """Điều chỉnh hay đảo chiều (spec 2026-12-11): VN-Index's fall from its peak of the past year beside the six-month rate direction."""
    from investment_agent.domain.market_phase import market_phase
    require_owner(request)
    store = _store(request)
    if store is None:
        return unavailable()
    today = now(request).astimezone(VN).date()
    series = {i: [(date.fromisoformat(o["date"]), o["value"]) for o in store.read(i)] for i in (*VIETNAM, *US)}
    closes = SeriesStore(Path(request.app.state.data_dir) / "trend-sources").read("VNINDEX-1d")
    return market_phase(closes, cycle=rate_cycle(series, today=today), today=today)


@router.get("/chain")
def chain(request: Request):
    """Chuỗi tác động vĩ mô: oil → inflation → rates → foreign flows → VN-Index, each link's direction over about a month."""
    require_owner(request)
    store = _store(request)
    if store is None:
        return unavailable()
    series = {i: [(date.fromisoformat(o["date"]), Decimal(o["value"])) for o in store.read(i)] for i in ("wti", "vn_ron95_price", "vn_cpi_yoy", *RATES, "foreign_net")}
    index = SeriesStore(Path(request.app.state.data_dir) / "trend-sources").read("VNINDEX-1d")
    series["vnindex"] = [(t.date(), Decimal(str(v))) for t, v in index]
    raw = lambda i: [(date.fromisoformat(o["date"]), o["value"]) for o in store.read(i)]  # noqa: E731
    spread = rate_spread(raw("vn_interbank_on"), sofr=raw("sofr"), effr=raw("fed_effr"))["points"]
    series["vnd_usd_spread"] = [(date.fromisoformat(p["date"]), Decimal(p["spread"])) for p in spread]
    today = now(request).astimezone(VN).date()
    omo = _omo(request, store, today)
    latest = omo["latest"]
    chain = macro_chain(series, today=today, omo={"date": latest["date"], "inject": latest["inject"], "absorb": latest["absorb"],
                                                   "net": omo["net"]} if latest else None)
    # watched companies holding net cash of a fifth of their market value or more: a higher deposit rate pays them (public figures)
    from investment_agent.services.cash_rank import cash_rank_rich
    return {**chain, "rate_sensitive": _rate_sensitive(request), "cash_rich": cash_rank_rich(Path(request.app.state.data_dir))}


RATE_SECTORS = ("Ngân hàng", "Bất động sản", "Dịch vụ tài chính")  # ICB names: banks, real estate, securities firms


def _rate_sensitive(request: Request) -> list[dict] | None:
    """The owner's held tickers in the sectors that move most with rates; read here only, never sent anywhere."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return None
    try:
        state = replay(list(LedgerBook(read_version(repo, owner, "ledger_events", "main", None)).effective().events))
    except RepositoryUnavailable:
        return None
    sectors = load_sectors(Path(request.app.state.data_dir))[0]
    held = sorted({p.security_id for p in state.positions if p.quantity + p.pending_quantity > 0})
    return [{"symbol": s, "sector": sectors[s]} for s in held if sectors.get(s) in RATE_SECTORS]


def _omo(request: Request, store: MacroStore, today: date) -> dict:
    index = SeriesStore(Path(request.app.state.data_dir) / "trend-sources").read("VNINDEX-1d")
    return omo_view(OmoStore(Path(request.app.state.data_dir)).sessions(), trading_days=[t.date() for t, _ in index], today=today)


@router.get("/liquidity")
def liquidity(request: Request):
    """Thanh khoản và tỷ giá: the central rate and its band, the open market, interbank rates by term, and the month's trade and FDI."""
    require_owner(request)
    store = _store(request)
    if store is None:
        return unavailable()
    today = now(request).astimezone(VN).date()
    dec = lambda i: [(date.fromisoformat(o["date"]), Decimal(o["value"])) for o in store.read(i)]  # noqa: E731
    last = lambda i: ({"date": o[-1]["date"], "value": o[-1]["value"]} if (o := store.read(i)) else None)  # noqa: E731
    return {"fx": central_view(dec("usd_vnd_central"), vcb=dec("usd_vnd_vcb"), today=today), "omo": _omo(request, store, today),
            "interbank": interbank_view({k: dec(k) for k in TERMS}),
            "external": {k: last(k) for k in ("vn_trade_balance", "vn_trade_balance_ytd", "vn_fdi_disbursed", "vn_fdi_disbursed_yoy")}}


@router.get("/sensitivity")
def sensitivity_view(request: Request):
    return sensitivity_span(request, "3y")


@router.get("/sensitivity/{span}")
def sensitivity_span(request: Request, span: str):
    """Độ nhạy với giá dầu và đồng USD over 3 years, 10 years or every common week: held tickers (largest cost first), then the
    watchlist; computed here on public prices."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if span not in SPANS:
        return error(404, "span_missing", "Khoảng đo phải là 3y, 10y hoặc all.")
    store = _store(request)
    if repo is None or store is None:
        return unavailable()
    try:
        state = replay(list(LedgerBook(read_version(repo, owner, "ledger_events", "main", None)).effective().events))
    except RepositoryUnavailable:
        return unavailable()
    costs = {p.security_id: p.total_cost for p in state.positions if p.quantity + p.pending_quantity > 0}
    factor = {k: [(date.fromisoformat(o["date"]), Decimal(o["value"])) for o in store.read(f"factor_{k}")] for k in ("oil", "usd")}
    prices = SeriesStore(Path(request.app.state.data_dir) / "trend-sources")
    closes = lambda symbol: [(t.date(), Decimal(str(v))) for t, v in prices.read(f"{symbol}-1d")]  # noqa: E731
    index = closes("VNINDEX")
    held = sorted(costs, key=lambda s: costs[s], reverse=True)
    symbols = held + [s for s in load_watchlist(Path(request.app.state.data_dir)).symbols if s not in costs]
    results = {}
    for symbol in symbols:
        results[symbol] = sensitivity(closes(symbol), index=index, oil=factor["oil"], usd=factor["usd"], weeks=SPANS[span])
    return {"span": span, "factors": {k: v[-1][0].isoformat() if v else None for k, v in factor.items()},
            "rows": [{"symbol": s, "held": s in costs, **results[s]} for s in symbols], "exposure": exposure(results, costs)}


@router.get("/us-chain")
def us_week_chain(request: Request):
    """Chuỗi liên thị trường trong tuần: US CPI → US rates → DXY → gold → USD/VND, each link's move over the last week (domain.us_chain)."""
    from investment_agent.services.us_week import us_week
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    return us_week(Path(request.app.state.data_dir), today=now(request).astimezone(VN).date())


class SjcGapRequest(ContractModel):
    threshold: str | None = Field(default=None, max_length=12)
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


WORLD_GOLD_MAX_AGE_DAYS = 7  # PAXG-USD, daily


def _gold_moves(data_dir: Path, store: MacroStore, today: date) -> dict:
    """Sụt từ đỉnh (world gold by PAXG-USD, SJC by Phú Quý's buying price as kept from 14/11/2026) and the 30-day pass-through."""
    from investment_agent.domain.deposit_book import GOLD_STALE_DAYS
    from investment_agent.domain.gold_moves import drawdown, pass_through
    from investment_agent.market.gold_price import gold_history
    from investment_agent.market.leading import SJC_KIND
    series = lambda key: [(date.fromisoformat(o["date"]), Decimal(o["value"])) for o in store.read(key)]  # noqa: E731
    world = [(date.fromisoformat(t[:10]), Decimal(v)) for t, v in SeriesStore(data_dir / "trend-sources").points("GOLD-1d")]
    sjc = [(date.fromisoformat(d), Decimal(v)) for d, v in gold_history(data_dir).get(SJC_KIND, {}).items()]
    return {"world": drawdown(world, today=today, max_age_days=WORLD_GOLD_MAX_AGE_DAYS),
            "sjc": drawdown(sjc, today=today, max_age_days=GOLD_STALE_DAYS),
            "pass_through": pass_through(sjc, series("xau_usd"), series("usd_vnd_vcb"), today=today)}


def _sjc_gap_view(request: Request, threshold, version: int) -> dict:
    store = _store(request)
    points = [{"date": o["date"], "value": o["value"]} for o in (store.read("sjc_gap_pct") if store else [])][-365:]
    moves = _gold_moves(Path(request.app.state.data_dir), store, now(request).astimezone(VN).date()) if store else None
    return {"points": points, "threshold": None if threshold is None else format(threshold, "f"), "version": version, "moves": moves}


@router.get("/gold-prices")
def gold_price_days(request: Request):
    """Giá vàng theo ngày: every kind's buying and selling price per chỉ, and the days kept."""
    from investment_agent.market.gold_chart import gold_view
    require_owner(request)
    return unavailable() if request.app.state.data_dir is None else gold_view(Path(request.app.state.data_dir))


@router.get("/sjc-gap")
def sjc_gap(request: Request):
    """Chênh lệch vàng SJC so với thế giới: the kept daily gap and the owner's alert threshold."""
    from investment_agent.services.sjc_gap import read_threshold
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    try:
        return _sjc_gap_view(request, *read_threshold(repo, owner))
    except RepositoryUnavailable:
        return unavailable()


@router.put("/sjc-gap")
def put_sjc_gap(request: Request, body: SjcGapRequest):
    from investment_agent.services.sjc_gap import RECORD, parse_threshold
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    try:
        threshold = parse_threshold(body.threshold)
    except ValueError:
        return error(422, "bad_threshold", "Ngưỡng là một số phần trăm lớn hơn 0 và nhỏ hơn 100, hoặc để trống để tắt nhắc.")
    try:
        record = repo.write(owner, *RECORD, {"threshold": None if threshold is None else format(threshold, "f")},
                            expected_version=body.expected_version, request_id=body.request_id)
        return _sjc_gap_view(request, threshold, record.version)
    except WRITE_ERRORS as exc:
        return write_error(exc)


@router.get("/signals")
def signals(request: Request):
    """Đèn tín hiệu rủi ro vĩ mô (spec 2026-11-21): five lights with their thresholds and the last 30 days of what each measures."""
    from investment_agent.domain.macro_signals import macro_signals
    from investment_agent.services.macro_signals import load_series
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    return {"signals": macro_signals(load_series(Path(request.app.state.data_dir)), today=now(request).astimezone(VN).date())}


@router.get("/us")
def us(request: Request):
    """Chứng khoán Mỹ: S&P 500, Nasdaq Composite and Dow Jones from FRED, each with its session date (market.us_indices)."""
    from investment_agent.market.us_indices import us_indices
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    return us_indices(MacroStore(Path(request.app.state.data_dir)), today=now(request).astimezone(VN).date())


@router.get("/asia")
def asia(request: Request):
    """Chứng khoán châu Á: the last read of Nikkei, KOSPI, Shanghai and Hang Seng (market.asia_indices), with the brief's line."""
    from investment_agent.market.asia_indices import asia_line, latest_asia
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    out = latest_asia(Path(request.app.state.data_dir))
    return {**out, "line": asia_line(out)} if out else {"status": "missing", "line": None}


@router.get("/us-calendar")
def us_calendar(request: Request):
    """Lịch vĩ mô Mỹ: the Fed's decisions and minutes and the CPI releases of the coming 60 days, in Vietnam time (market.us_calendar)."""
    import json as _json

    from investment_agent.market.us_calendar import FILE, upcoming
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    path = Path(data_dir).joinpath(*FILE)
    saved = _json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    today = now(request).astimezone(VN).date()
    return {"updated_on": saved.get("updated_on"), "events": [{k: e[k] for k in ("kind", "on", "at", "text", "source")}
                                                              for e in upcoming(Path(data_dir), today=today, days=60)]}


@router.get("/fed-path")
def fed_path(request: Request):
    """Lộ trình Fed dự kiến (spec 2026-12-11): the FOMC's latest projections against the round before, today's range and EFFR."""
    import json as _json

    from investment_agent.market.fed_path import FILE, fed_path_view
    require_owner(request)
    store = _store(request)
    if store is None:
        return unavailable()
    path = Path(request.app.state.data_dir).joinpath(*FILE)
    saved = _json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    return fed_path_view(saved, effr=[(date.fromisoformat(o["date"]), o["value"]) for o in store.read("fed_effr")])


@router.get("/spread")
def spread(request: Request):
    """Chênh lệch lãi suất VND–USD: the State Bank's overnight interbank average less SOFR (else EFFR), each stored day."""
    require_owner(request)
    store = _store(request)
    if store is None:
        return unavailable()
    import json as _json

    from investment_agent.market.fed_path import FILE as FED_FILE
    read = lambda i: [(date.fromisoformat(o["date"]), o["value"]) for o in store.read(i)]  # noqa: E731
    fed_file = Path(request.app.state.data_dir).joinpath(*FED_FILE)
    fed = _json.loads(fed_file.read_text(encoding="utf-8")) if fed_file.is_file() else {}
    return {**rate_spread(read("vn_interbank_on"), sofr=read("sofr"), effr=read("fed_effr")),
            "term": term_spread(read("deposit_12m"), fed=fed, today=now(request).astimezone(VN).date())}


class EventsRequest(ContractModel):
    events: list[dict] = Field(max_length=MAX_EVENTS)
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _events_view(request: Request, events: list[dict], version: int) -> dict:
    return {"version": version, **events_view(events, today=now(request).astimezone(VN).date())}


@router.get("/events")
def get_events(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _events_view(request, *read_events(repo, owner))
    except RepositoryUnavailable:
        return unavailable()


@router.put("/events")
def put_events(request: Request, body: EventsRequest):
    """Lịch và nhật ký vĩ mô: the owner's whole list as sent; nothing is filled in from elsewhere."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        events = merge_events(read_events(repo, owner)[0], body.events)
        version = repo.write(owner, *EVENTS_RECORD, {"events": events}, expected_version=body.expected_version, request_id=body.request_id).version
        return _events_view(request, events, version)
    except EventError as exc:
        return error(422, exc.code, exc.message)
    except WRITE_ERRORS as exc:
        return write_error(exc)


class GdpForecastsRequest(ContractModel):
    forecasts: list[dict] = Field(max_length=60)
    expected_version: int = Field(strict=True, ge=0)


def _gdp(request: Request, forecasts: dict) -> dict:
    import json as _json

    from investment_agent.market.vn_gdp import FILE, gdp_view
    data_dir = Path(request.app.state.data_dir)
    path = data_dir.joinpath(*FILE)
    saved = _json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    from investment_agent.domain.golden_rule import golden_rule, target_row
    from investment_agent.domain.inflation_target import inflation_vs_target
    avg = _points(data_dir, "vn_cpi_avg_ytd")
    cpi = MacroStore(data_dir).read("vn_cpi_yoy")
    wb_cpi = [(date.fromisoformat(o["date"]), o["value"]) for o in MacroStore(data_dir).read("wb_vn_cpi_yoy")]
    return {"version": forecasts["version"],
            **gdp_view(saved, forecasts["forecasts"], cpi_latest=(cpi[-1]["date"], cpi[-1]["value"]) if cpi else None),
            # MAI buổi 1 (19/12/2026); chi_tieu: the owner's GDP and inflation targets, on this page only
            "nguyen_tac_vang": {**golden_rule(saved.get("years") or [], wb_cpi), "chi_tieu": target_row(forecasts["forecasts"], avg)},
            "lam_phat_chi_tieu": inflation_vs_target(avg, _points(data_dir, "vn_core_cpi_avg_ytd"), forecasts["forecasts"])}


def _points(data_dir: Path, indicator: str) -> list[tuple[date, str]]:
    return [(date.fromisoformat(o["date"]), o["value"]) for o in MacroStore(data_dir).read(indicator)]


@router.get("/indicator-groups")
def indicator_groups_view(request: Request):
    """Chỉ báo Dẫn dắt / Trùng / Trễ (MAI buổi 1, owner 19/12/2026): the stored Vietnam series in the lesson's three groups."""
    import json as _json
    from investment_agent.domain.indicator_groups import SERIES, indicator_groups
    require_owner(request)
    store = _store(request)
    if store is None:
        return unavailable()
    series = {n: [(date.fromisoformat(o["date"]), o["value"]) for o in store.read(n)] for n in SERIES}
    path = Path(request.app.state.data_dir) / "macro" / "vn-gdp.json"
    gdp = (_json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}).get("years") or []
    return indicator_groups(series, gdp)


@router.get("/transmission")
def transmission_view(request: Request):
    """Lãi suất ngắn–dài và truyền dẫn tiền tệ (MAI buổi 1, bước 4 và 5, owner 19/12/2026); credit, cash and the Fisher reference from the
    owner's targets (MAI buổi 3), on this page only."""
    from investment_agent.domain.money_demand import credit_and_cash, fisher
    from investment_agent.domain.monetary_transmission import rate_spread, transmission
    from investment_agent.market.omo import OmoStore
    from investment_agent.market.vn_gdp import read_forecasts
    require_owner(request)
    store = _store(request)
    if store is None:
        return unavailable()
    data_dir = Path(request.app.state.data_dir)
    m2 = _points(data_dir, "m2_vn")
    on, m1 = _points(data_dir, "vn_interbank_on"), _points(data_dir, "vn_interbank_1m")
    return {"lai_suat_ngan_dai": rate_spread(_points(data_dir, "vn10y"), on, m1),
            "truyen_dan": transmission(m2=m2, on=on, m1=m1, omo=OmoStore(data_dir).sessions(), today=now(request).astimezone(VN).date()),
            "tin_dung_tien_mat": credit_and_cash(_points(data_dir, "vn_credit_ytd"), m2, _points(data_dir, "vn_cash_m2")),
            "fisher": fisher(m2, read_forecasts(data_dir)["forecasts"])}


@router.get("/corridor")
def corridor_route(request: Request):
    """Hành lang lãi suất điều hành (MAI buổi 3, owner 19/12/2026): interbank rates against NHNN's refinancing rate."""
    from investment_agent.domain.rate_corridor import corridor
    from investment_agent.market.omo import OmoStore
    from investment_agent.market.policy_rates import PolicyRateStore
    require_owner(request)
    if _store(request) is None:
        return unavailable()
    data_dir = Path(request.app.state.data_dir)
    rates = PolicyRateStore(data_dir).read()
    return corridor(**{k: rates.get(k, []) for k in ("refinancing", "discount", "reserve")}, omo=OmoStore(data_dir).sessions(),
                    **{k: _points(data_dir, f"vn_interbank_{k2}") for k, k2 in (("on", "on"), ("w1", "1w"), ("m1", "1m"))})


@router.get("/rate-rises")
def rate_rises_route(request: Request):
    """Lãi suất đạt đỉnh và chứng khoán tạo đáy (spec 2026-12-26 dự đoán 2027): past runs of rising deposit rates beside VN-Index's bottoms."""
    from investment_agent.domain.rate_rises import moved, rises, with_lows
    from investment_agent.market.policy_rates import PolicyRateStore
    from investment_agent.market.series import SeriesStore
    from investment_agent.market.vn_deposit_year import deposit_years
    require_owner(request)
    if _store(request) is None:
        return unavailable()
    data_dir = Path(request.app.state.data_dir)
    years = [(y["year"], Decimal(y["value"])) for y in deposit_years(data_dir)]
    closes = [(t.date(), Decimal(str(v))) for t, v in SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d") if v]
    policy = (PolicyRateStore(data_dir).read().get("refinancing") or [None])[-1]
    return {"spells": with_lows(rises(years), closes) if years else [], "from": years[0][0] if years else None, "to": years[-1][0] if years else None,
            "now": {k: moved([(d, Decimal(v)) for d, v in _points(data_dir, k)]) for k in ("deposit_12m", "vn_interbank_1m", "vn10y")},
            "refinancing": {"value": policy["value"], "applied": policy["applied"]} if policy else None}


@router.get("/fx-pressure")
def fx_pressure_route(request: Request):
    """Áp lực tỷ giá và cán cân thanh toán (MAI buổi 4, owner 20/12/2026)."""
    from investment_agent.services.fx_pressure import read_fx_pressure
    require_owner(request)
    if _store(request) is None:
        return unavailable()
    return read_fx_pressure(Path(request.app.state.data_dir), now(request).astimezone(VN).date())


@router.get("/fiscal")
def fiscal_route(request: Request):
    """Tài khóa và phối hợp chính sách (MAI buổi 3, owner 19/12/2026): the budget since January beside the monetary label."""
    from investment_agent.domain.fiscal_stance import fiscal_view, policy_mix
    from investment_agent.domain.monetary_transmission import transmission
    from investment_agent.domain.public_debt import public_debt_view
    from investment_agent.market.fiscal import FiscalStore
    from investment_agent.market.public_debt import load_public_debt, read_external
    require_owner(request)
    if _store(request) is None:
        return unavailable()
    data_dir = Path(request.app.state.data_dir)
    view, today = fiscal_view(FiscalStore(data_dir).months()), now(request).astimezone(VN).date()
    money = transmission(m2=[], on=[], m1=_points(data_dir, "vn_interbank_1m"), omo=[], today=today)
    return {"tai_khoa": view, "phoi_hop": policy_mix(money["nhan"], view.get("nhan")),
            "no_cong": public_debt_view(load_public_debt(), read_external(data_dir), today=today)}


@router.get("/shocks")
def shocks_route(request: Request):
    """Bốn cú sốc cung – cầu (MAI buổi 3, owner 19/12/2026): GDP growth and inflation against the period before, by quarter and by year."""
    require_owner(request)
    if _store(request) is None:
        return unavailable()
    return _read_shocks(Path(request.app.state.data_dir))


_war_live: dict[str, tuple] = {}  # url -> (when, answer): Coinbase is asked at most once a minute


def _live_get(url: str) -> str:
    import httpx
    response = httpx.get(url, timeout=10, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
    response.raise_for_status()
    return response.text


@router.get("/war")
def war_route(request: Request):
    """Chiến sự (owner 02/01/2027): the headlines war-news kept, beside oil, gold, Bitcoin, USD/VND and DXY against before 01/01/2027."""
    from investment_agent.market.war_board import war_view
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    moment = now(request)

    def get(url: str) -> str:
        hit = _war_live.get(url)
        if not hit or not timedelta(0) <= moment - hit[0] < timedelta(minutes=1):
            hit = _war_live[url] = (moment, _live_get(url))
        return hit[1]
    return war_view(Path(request.app.state.data_dir), get=get, now=moment)


@router.get("/clock")
def clock_route(request: Request):
    """Đồng hồ đầu tư (MAI buổi 5, owner 20/12/2026): the shocks' periods as the lesson's phases, beside HOSE's sectors in those years."""
    from investment_agent.domain.investment_clock import clock
    from investment_agent.market.sector_closes import sector_year_returns
    require_owner(request)
    if _store(request) is None:
        return unavailable()
    from investment_agent.market.clock_chains import clock_chains
    from investment_agent.market.value_chain_scores import scored_chains
    from investment_agent.market.value_chains import VALUE_CHAINS_PATH, load_value_chains
    data_dir = Path(request.app.state.data_dir)
    returns, sectors = sector_year_returns(data_dir)
    out = clock(_read_shocks(data_dir), returns, sectors)
    config = load_value_chains(getattr(request.app.state, "value_chains_path", VALUE_CHAINS_PATH))
    chains = scored_chains(data_dir, config, today=now(request).astimezone(VN).date(), held=set())
    return {**out, "chuoi_theo_pha": clock_chains(out, chains)}


@router.get("/sector-impact")
def sector_impact_route(request: Request):
    """Sự kiện vĩ mô → ngành (MAI buổi 5 mục 8, owner 21/12/2026): each group of macro variables with every value chain it reaches."""
    from investment_agent.market.macro_impact import macro_impact
    from investment_agent.market.value_chain_scores import scored_chains
    from investment_agent.market.value_chains import VALUE_CHAINS_PATH, load_value_chains
    require_owner(request)
    if _store(request) is None:
        return unavailable()
    today = now(request).astimezone(VN).date()
    config = load_value_chains(getattr(request.app.state, "value_chains_path", VALUE_CHAINS_PATH))
    out = macro_impact(scored_chains(Path(request.app.state.data_dir), config, today=today, held=set()), with_reading=True)
    return {"ngay": today.isoformat(), **out}


def _read_shocks(data_dir: Path) -> dict:
    import json as _json

    from investment_agent.domain.golden_rule import golden_rule
    from investment_agent.domain.macro_shock import shocks
    from investment_agent.market.quarterly import QuarterStore
    path = data_dir / "macro" / "vn-gdp.json"
    gdp = (_json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}).get("years") or []
    return shocks(golden_rule(gdp, _points(data_dir, "wb_vn_cpi_yoy"))["nam"], QuarterStore(data_dir).quarters())


@router.get("/summary")
def summary_route(request: Request):
    """Bảng tóm tắt vĩ mô (spec 2026-12-20): the labels of the blocks below it, for this page only."""
    from investment_agent.services.macro_summary import read_summary
    require_owner(request)
    if _store(request) is None:
        return unavailable()
    return read_summary(Path(request.app.state.data_dir), now(request).astimezone(VN).date())


@router.get("/cpi-basket")
def cpi_basket_view(request: Request):
    """Đóng góp vào CPI theo nhóm hàng (MAI buổi 2.2, owner 19/12/2026): the published weights; the page does the sums, nothing is kept."""
    from investment_agent.domain.cpi_basket import cpi_basket
    require_owner(request)
    return cpi_basket()


@router.get("/customs")
def customs_view(request: Request):
    """Xuất nhập khẩu theo tháng (Hải quan) on Vĩ mô (owner, 21/12/2026): every customs series by month and the chains that read it."""
    from investment_agent.domain.customs_table import chains_by_series, customs_table
    from investment_agent.market.customs_imports import SERIES
    from investment_agent.market.value_chains import load_value_chains
    require_owner(request)
    store = _store(request)
    if store is None:
        return unavailable()
    return customs_table({k: store.read(k) for k in SERIES}, chains_by_series(load_value_chains()),
                         today=now(request).astimezone(VN).date())


@router.get("/gdp")
def gdp(request: Request):
    """Tăng trưởng GDP Việt Nam (spec 2026-12-11): the World Bank's yearly figures and the forecasts the owner typed, each ranked."""
    from investment_agent.market.vn_gdp import read_forecasts
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    return _gdp(request, read_forecasts(Path(request.app.state.data_dir)))


@router.put("/gdp-forecasts")
def put_gdp_forecasts(request: Request, body: GdpForecastsRequest):
    """The owner's whole list of GDP and CPI forecasts as sent, each with its source; nothing is filled in from elsewhere."""
    from investment_agent.market.vn_gdp import ForecastError, save_forecasts
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    try:
        return _gdp(request, save_forecasts(Path(request.app.state.data_dir), body.forecasts, expected_version=body.expected_version))
    except ForecastError as exc:
        return error(409 if exc.code == "version_conflict" else 422, exc.code, exc.message)


@router.post("/{indicator}/observations")
def enter(request: Request, indicator: str, body: ManualObservation):
    require_owner(request)
    store = _store(request)
    if request.app.state.personal_repository is None or store is None:
        return unavailable()
    spec = next((i for i in load_indicators() if i["id"] == indicator), None)
    if spec is None:
        return error(404, "indicator_missing", "Không có chỉ số này.")
    if spec["source"]["kind"] != "manual" and not spec["source"].get("manual_fallback"):
        return error(409, "indicator_automatic", "Chỉ số này được cập nhật tự động, không nhập tay.")
    try:
        value = Decimal(body.value.strip().replace(" ", "").replace(",", "."))
    except InvalidOperation:
        value = None
    if value is None or not value.is_finite():
        return error(422, "invalid_value", "Giá trị phải là một số.")
    # a monthly figure is kept at its month's end, never at the day it was typed (that mixed months up in the trend)
    if spec.get("period") == "month":
        if body.month is None:
            return error(422, "month_required", "Chỉ số theo tháng: chọn tháng của số liệu.")
        y, m = (int(x) for x in body.month.split("-"))
        day = date(y, m, calendar.monthrange(y, m)[1])
        if day > now(request).astimezone(VN).date():
            return error(422, "future_date", "Tháng số liệu chưa kết thúc.")
    else:
        if body.date is None:
            return error(422, "date_required", "Chọn ngày của số liệu.")
        day = body.date
        if day > now(request).astimezone(VN).date():
            return error(422, "future_date", "Ngày số liệu không được ở tương lai.")
        # a figure of the trading session (rates, yields, HOSE's foreign flows and value) is never kept on a day without a session
        if spec.get("period") == "session" and not _is_session(day):
            back = day - timedelta(days=1)
            while not _is_session(back):
                back -= timedelta(days=1)
            return error(422, "not_a_session", f"Ngày {day.strftime('%d/%m/%Y')} là ngày nghỉ, không có phiên giao dịch: chọn phiên gần nhất "
                                                f"({back.strftime('%d/%m/%Y')}).")
    plain = format(value.normalize(), "f")
    store.upsert(indicator, [(day, plain)], entry="manual", source_url=body.source_url)
    return {"indicator": indicator, "date": day.isoformat(), "value": plain}
