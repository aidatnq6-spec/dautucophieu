"""The HOSE listing, the end-of-day board and corporate events from VNDirect's public finfo API, after Vnstock 6.0.0 (11/2026)
dropped the free sources the brief and Lịch sự kiện used (VCI listing, price board and company events). No key; robots.txt answers
404, so nothing is disallowed (checked 13/11/2026).

The board rows keep the shape and units Vnstock's price board had, so the brief's maths is unchanged: prices in đồng, matched value
in million đồng, foreign values in đồng. The board is end of day (VNDirect's daily prices), not live. A ticker without a trade has
match_price 0, as before; one without a foreign row has no foreign figures (not zero).
"""

import json
from datetime import date, timedelta
from typing import Callable

from investment_agent.market.hose_joined import MOVED

BASE = "https://api-finfo.vndirect.com.vn/v4/"
LISTING_URL = BASE + "stocks?q=type:STOCK~floor:HOSE~status:LISTED&size=9999&fields=code,type,floor,listedDate"
INDUSTRY_URL = BASE + "industry_classification?q=industryLevel:2&size=100"
INDUSTRY3_URL = BASE + "industry_classification?q=industryLevel:3&size=200"  # Trung vị ngành cấp 3 (28/11/2026)
INDUSTRY4_URL = BASE + "industry_classification?q=industryLevel:4&size=500"  # securities firms' peers (27/11/2026)
BOARD_URL = (BASE + "stock_prices?q=floor:HOSE~date:gte:{start}~date:lte:{end}&size=9999"
             "&fields=code,date,basicPrice,close,nmVolume,nmValue,ceilingPrice,floorPrice,high,low")
INDEX_LEVELS_URL = BASE + "vnmarket_prices?sort=date:desc&q=code:{index}~date:gte:{start}&size=10&fields=code,date,close"
FOREIGN_URL = BASE + "foreigns?q=floor:HOSE~tradingDate:{day}&size=9999"
EVENTS_URL = BASE + "events?q=code:{symbol}~disclosureDate:gte:{since}&size=500&sort=disclosureDate:desc"
PROPRIETARY_INDEX_URL = BASE + "proprietary_trading?q=code:VNINDEX~date:lte:{day}&sort=date:desc&size=1"
PROPRIETARY_STOCKS_URL = BASE + "proprietary_trading?q=type:STOCK~floor:HOSE~date:{day}&size=9999"
BOARD_LOOKBACK_DAYS = 10


def default_get(url: str) -> str:
    import httpx
    response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
    response.raise_for_status()
    return response.text


def _data(get: Callable[[str], str], url: str) -> list[dict]:
    return json.loads(get(url)).get("data", [])


SHARES_URL = BASE + "ratios/latest?filter=ratioCode:OUTSTANDING_SHARES&where=code:{codes}&order=reportDate&fields=code,value,reportDate"


def outstanding_shares(symbols: list[str], get: Callable[[str], str] = default_get, *, batch: int = 200):
    """Shares outstanding of many tickers (VNDirect ratio OUTSTANDING_SHARES), a few calls of `batch` codes; a ticker without one is left out."""
    from decimal import Decimal
    out = {}
    for i in range(0, len(symbols), batch):
        for r in _data(get, SHARES_URL.format(codes=",".join(symbols[i:i + batch]))):
            if r.get("code") and r.get("value"):
                out[r["code"]] = Decimal(str(int(r["value"])))
    return out


def hose_listing(get: Callable[[str], str] = default_get, *, known_names: dict[str, str] | None = None) -> dict:
    """HOSE stock symbols, each one's ICB level-2 code and the level-2 names. Names already known (the ones the brief has shown so
    far) are kept, so a sector keeps its name; VNDirect's name is used for a code not seen before."""
    rows = [r for r in _data(get, LISTING_URL) if r.get("code")]
    symbols = sorted({str(r["code"]).upper() for r in rows})
    wanted, codes, names = set(symbols), {}, {}
    for row in _data(get, INDUSTRY_URL):
        code = str(row.get("industryCode") or "")
        if not code:
            continue
        names[code] = str(row.get("vietnameseName") or code).strip()
        for symbol in str(row.get("codeList") or "").split(","):
            if symbol.strip().upper() in wanted:
                codes[symbol.strip().upper()] = code
    out = {"symbols": symbols, "icb_codes": codes, "icb_names": {**names, **{c: n for c, n in (known_names or {}).items() if c in names}},
           # a ticker VNDirect has not classified yet (newly listed: AMY, DVV in 11/2026) keeps its listing day, to say why (28/11/2026)
           "listed_dates": {str(r["code"]).upper(): str(r["listedDate"])[:10] for r in rows
                            if r.get("listedDate") and str(r["code"]).upper() not in codes},
           # from the day 299 tickers came over from HNX, the day each one joined HOSE (spec 2027-01-01): market.hose_joined
           "joined": {str(r["code"]).upper(): day for r in rows if (day := str(r.get("listedDate") or "")[:10]) >= MOVED}}
    try:  # level 4 serves Trung vị ngành's peers: a failure leaves it out (asked again next run), never the listing
        level4, names4 = {}, {}
        for row in _data(get, INDUSTRY4_URL):
            if not row.get("industryCode"):
                continue
            names4[str(row["industryCode"])] = str(row.get("vietnameseName") or row["industryCode"]).strip()  # cấp 4 names (28/11/2026)
            for symbol in str(row.get("codeList") or "").split(","):
                if symbol.strip().upper() in wanted:
                    level4[symbol.strip().upper()] = str(row["industryCode"])
        out["icb4_codes"], out["icb4_names"] = level4, names4
    except Exception:  # noqa: BLE001 - any failure of this one call
        pass
    try:  # level 3 from its own member lists (VNDirect's higherLevelCode is not uniform); a failure leaves out only level 3
        level3, names3 = {}, {}
        for row in _data(get, INDUSTRY3_URL):
            if not row.get("industryCode"):
                continue
            names3[str(row["industryCode"])] = str(row.get("vietnameseName") or row["industryCode"]).strip()
            for symbol in str(row.get("codeList") or "").split(","):
                if symbol.strip().upper() in wanted:
                    level3[symbol.strip().upper()] = str(row["industryCode"])
        out["icb3_codes"], out["icb3_names"] = level3, names3
    except Exception:  # noqa: BLE001 - any failure of this one call
        pass
    return out


def price_board(symbols: list[str], get: Callable[[str], str] = default_get, *, today: date | None = None) -> list[dict]:
    """The latest session's end-of-day row of each asked symbol, in the units Vnstock's price board used."""
    today = today or date.today()
    rows = _data(get, BOARD_URL.format(start=(today - timedelta(days=BOARD_LOOKBACK_DAYS)).isoformat(), end=today.isoformat()))
    if not rows:
        return []
    latest = max(r["date"] for r in rows)
    foreign = {str(f["code"]).upper(): f for f in _data(get, FOREIGN_URL.format(day=latest))}
    wanted, out = {s.upper() for s in symbols}, []
    for r in rows:
        symbol = str(r.get("code") or "").upper()
        if r.get("date") != latest or symbol not in wanted:
            continue
        traded = (r.get("nmVolume") or 0) > 0
        f = foreign.get(symbol)
        thousand = lambda field: round(r[field] * 1000) if r.get(field) else None  # noqa: E731 - thousand đồng to đồng
        out.append({"symbol": symbol, "trading_date": latest, "ref_price": round((r.get("basicPrice") or 0) * 1000),
                    "ceiling": thousand("ceilingPrice"), "floor": thousand("floorPrice"),
                    "highest": thousand("high") if traded else None, "lowest": thousand("low") if traded else None,
                    "match_price": round((r.get("close") or 0) * 1000) if traded else 0,
                    "accumulated_value": (r.get("nmValue") or 0) / 1_000_000, "accumulated_volume": int(r.get("nmVolume") or 0),
                    "foreign_buy_volume": int(f["buyVol"]) if f and f.get("buyVol") is not None else None,
                    "foreign_sell_volume": int(f["sellVol"]) if f and f.get("sellVol") is not None else None,
                    "foreign_buy_value": f.get("buyVal") if f else None, "foreign_sell_value": f.get("sellVal") if f else None})
    return out


def sector_codes(get: Callable[[str], str] = default_get) -> dict[str, tuple[str, str]]:
    """Every listed ticker VNDirect classifies at ICB level 2: symbol → (code, VNDirect's own name)."""
    out = {}
    for row in _data(get, INDUSTRY_URL):
        code = str(row.get("industryCode") or "")
        for symbol in str(row.get("codeList") or "").split(","):
            if code and symbol.strip():
                out[symbol.strip().upper()] = (code, str(row.get("vietnameseName") or code).strip())
    return out


def index_members(group: str, get: Callable[[str], str] = default_get) -> list[str]:
    """Members of an index group as VNDirect's listing marks them; only VN30 is marked, so other groups come back empty."""
    rows = _data(get, BASE + f"stocks?q=indexCode:{group}&size=500&fields=code,indexCode")
    return sorted({str(r["code"]).upper() for r in rows if str(r.get("indexCode") or "") == group and r.get("code")})


def index_levels(index: str, get: Callable[[str], str] = default_get, *, today: date | None = None) -> list[tuple]:
    """The last two closes of an index as (15:00 of that day, level), oldest first: the board shows the last against the one
    before (end of day; VNDirect serves no minute bars)."""
    from datetime import datetime, time, timezone
    vn = timezone(timedelta(hours=7))
    start = ((today or date.today()) - timedelta(days=14)).isoformat()
    rows = sorted(_data(get, INDEX_LEVELS_URL.format(index=index.upper(), start=start)), key=lambda r: r["date"])[-2:]
    return [(datetime.combine(date.fromisoformat(r["date"]), time(15, 0), vn), format(r["close"], "f") if isinstance(r["close"], str)
             else str(r["close"])) for r in rows if r.get("close")]


def events(symbol: str, get: Callable[[str], str] = default_get, *, today: date | None = None, years: int = 2) -> list[dict]:
    """The ticker's events disclosed in the last `years` years (raw VNDirect rows; corporate_events.normalise reads them). VNDirect sends
    each event twice, "<n>.VN" and its English twin "<n>.EN_GB"; only the Vietnamese one is kept, or sums count it twice."""
    since = ((today or date.today()) - timedelta(days=365 * years)).isoformat()
    return [r for r in _data(get, EVENTS_URL.format(symbol=symbol.upper(), since=since)) if not is_english_twin(r)]


def is_english_twin(event: dict) -> bool:
    return str(event.get("id") or "").endswith("EN_GB")

SHAREHOLDERS_URL = BASE + "shareholders?q=code:{symbol}&size=500"
FOREIGN_ROOM_URL = BASE + "foreigns?q=code:{symbol}&size=1&sort=tradingDate:desc"
_HOLDER_ONLY = ("Cổ đông lớn", "Nhóm cổ đông lớn")
_TYPE = {"PERSON": "Individual", "COMPANY": "Organization"}


def _count(value) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def company_people(symbol: str, get: Callable[[str], str] = default_get, *, shares: str | None) -> dict:
    """Cổ đông lớn và ban lãnh đạo from VNDirect: every disclosed holder (stake as a ratio, with the day of its disclosure); the
    officers are the holders with an office (VNDirect lists only officers who hold shares; a relative of one is a holder, not an
    officer). Foreign stake and room from today's foreign room against the shares outstanding. State stake, free float and the
    holdings by owner type have no VNDirect source and stay empty."""
    rows = _data(get, SHAREHOLDERS_URL.format(symbol=symbol.upper()))
    holders, officers = [], []
    for r in rows:
        pct = r.get("ownershipPct")
        percent = pct / 100 if isinstance(pct, (int, float)) else None
        name, role = str(r.get("shareholderName") or "").strip(), str(r.get("roleType") or "").strip()
        holders.append({"name": name, "type": _TYPE.get(str(r.get("shareholderType") or "")), "quantity": _count(r.get("numberOfShares")),
                        "percent": percent, "updated": (r.get("effectiveDate") or "")[:10] or None})
        if role and role not in _HOLDER_ONLY and " của " not in role:
            officers.append({"name": name, "position": role, "percent": percent, "quantity": _count(r.get("numberOfShares"))})
    ownership = None
    room = _data(get, FOREIGN_ROOM_URL.format(symbol=symbol.upper()))
    if room and shares:
        from decimal import Decimal
        total, left, outstanding = room[0].get("totalRoom"), room[0].get("currentRoom"), Decimal(str(shares))
        ratio = lambda v: format((Decimal(str(v)) / outstanding).quantize(Decimal("0.0001")).normalize(), "f")  # noqa: E731
        ownership = {"foreign": ratio(total - left) if total is not None and left is not None else None,
                     "foreign_max": ratio(total) if total is not None else None, "state": None, "free_float": None}
    return {"shareholders": holders, "officers": officers, "ownership": ownership, "structure": None}


def proprietary_trading(session_date: date, get: Callable[[str], str] = default_get) -> dict:
    """Tự doanh (brief.proprietary): VNDirect's latest VNINDEX row up to session_date, then that day's HOSE ticker rows.
    VNDirect posts them some sessions late, so the row's own date is what the brief shows (checked 27/11/2026)."""
    found = _data(get, PROPRIETARY_INDEX_URL.format(day=session_date.isoformat()))
    if not found:
        return {"index": None, "stocks": []}
    return {"index": found[0], "stocks": _data(get, PROPRIETARY_STOCKS_URL.format(day=str(found[0]["date"])[:10]))}
