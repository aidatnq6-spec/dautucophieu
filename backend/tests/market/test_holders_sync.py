"""Đọc cổ đông và giao dịch nội bộ hằng đêm (owner, 15/12/2026): the 20:00 run refreshes every watched ticker's holders (30 days) and
HOSE notices (a day) as the ticker page does, so the ownership and ESOP signs cover the whole watchlist."""

import json
from datetime import datetime, timedelta, timezone

from investment_agent.market.company_people import PeopleStore
from investment_agent.market.holders_sync import sync_holders
from investment_agent.market.insider_deals import InsiderStore

NOW = datetime(2026, 12, 15, 13, tzinfo=timezone.utc)


def people_fetch(symbol):
    if symbol == "BAD":
        raise RuntimeError("source down")
    return {"shareholders": [{"name": "Quỹ A", "type": "Organization", "quantity": 1, "percent": 0.1, "updated": "2026-01-01"}],
            "officers": [], "ownership": None, "structure": None}


def get(url):
    if "BAD" in url:
        raise RuntimeError("source down")
    return json.dumps({"data": []})


def test_every_watched_ticker_is_refreshed_when_due_and_failures_are_counted(tmp_path):
    PeopleStore(tmp_path).save("FRESH", {"schema": 3, "symbol": "FRESH", "shareholders": [], "officers": [], "ownership": None, "structure": None,
                                         "fetched_at": (NOW - timedelta(days=3)).isoformat(), "source": "vndirect:finfo"})
    slept = []
    out = sync_holders(tmp_path, ["AAA", "FRESH", "BAD"], people_fetch=people_fetch, get=get, now=NOW, sleep=slept.append)
    assert out == {"status": "partial", "symbols": 3, "people": {"refreshed": 1, "kept": 1, "failed": 1},
                   "insider": {"refreshed": 2, "kept": 0, "failed": 1}}
    assert PeopleStore(tmp_path).read("AAA")["fetched_at"] == NOW.isoformat()
    assert InsiderStore(tmp_path).read("FRESH")["fetched_at"] == NOW.isoformat()
    assert len(slept) == 2  # a pause between tickers
    again = sync_holders(tmp_path, ["AAA"], people_fetch=people_fetch, get=get, now=NOW + timedelta(hours=1), sleep=slept.append)
    assert again["status"] == "ok" and again["people"]["kept"] == 1 and again["insider"]["kept"] == 1  # nothing due within the day
