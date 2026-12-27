"""Đọc báo cáo mới mỗi đêm trong mùa (spec 27/12/2026, phần 1). Figures are made up."""
import json
from datetime import date, datetime, timedelta, timezone

import pytest

from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.reporting_season import has_quarter, is_whole, season_quarter
from investment_agent.market.statements import LINES_VERSION, StatementStore, sync_statements

NOW = datetime(2027, 1, 22, 13, tzinfo=timezone.utc)
STEEL = "Tài nguyên Cơ bản"


@pytest.mark.parametrize("day, quarter", [
    (date(2027, 1, 9), None), (date(2027, 1, 10), "2026-Q4"), (date(2027, 3, 1), "2026-Q4"), (date(2027, 3, 2), None),
    (date(2027, 4, 9), None), (date(2027, 4, 10), "2027-Q1"), (date(2027, 5, 30), "2027-Q1"), (date(2027, 5, 31), None), (date(2026, 10, 10), "2026-Q3")])
def test_a_season_runs_from_the_tenth_to_the_sixtieth_day_after_the_quarter(day, quarter):
    assert season_quarter(day) == quarter


def test_a_quarter_is_out_once_its_parent_profit_is_stored():
    assert has_quarter({"quarters": {"2026-Q4": {"npat_parent": "-5"}}}, "2026-Q4")
    assert not has_quarter({"quarters": {"2026-Q4": {"revenue": "5"}, "2026-Q3": {"npat_parent": "5"}}}, "2026-Q4")
    assert not has_quarter(None, "2026-Q4")


def test_a_quarter_is_whole_once_its_cash_flow_is_in_too_and_in_q4_the_years():
    # VNDirect posts the cash flow days after the profit for some tickers: ten of 59 in Q4/2024, six in Q4/2025, up to 14 days
    q = {"npat_parent": "5", "cfo": "3"}
    assert not is_whole({"quarters": {"2026-Q3": {"npat_parent": "5"}}}, "2026-Q3") and is_whole({"quarters": {"2026-Q3": q}}, "2026-Q3")
    assert not is_whole({"quarters": {"2026-Q4": q}, "years": {"2026": {"npat_parent": "9"}}}, "2026-Q4")
    assert is_whole({"quarters": {"2026-Q4": q}, "years": {"2026": {"npat_parent": "9", "cfo": "7"}}}, "2026-Q4")
    assert is_whole({"kind": "bank", "quarters": {"2026-Q4": {"npat_parent": "5"}}}, "2026-Q4")  # no cash flow is kept for a bank
    assert not is_whole({"quarters": {"2026-Q4": {"cfo": "3"}}}, "2026-Q4") and not is_whole(None, "2026-Q4")


def _save(store, symbol, *, days, quarter="2026-Q3", cfo=True):
    store.save({"symbol": symbol, "fetched_at": (NOW - timedelta(days=days)).isoformat(), "source": "vndirect:finfo", "lines_version": LINES_VERSION,
                "quarters": {quarter: {"npat_parent": "100", **({"cfo": "80"} if cfo else {})}},
                "years": {quarter[:4]: {"npat_parent": "400", **({"cfo": "300"} if cfo else {})}}, "year_end_close": {"2025": {"date": "2025-12-31", "close": "10"}},
                "quarter_end_close": {}})


def _get(url):
    return json.dumps({"data": []})


def test_tickers_still_without_the_quarter_are_read_every_night_beside_the_limit(tmp_path):
    store = StatementStore(tmp_path)
    for s in ("AAA", "BBB", "CCC"):
        _save(store, s, days=1)
    _save(store, "DDD", days=1, quarter="2026-Q4")   # already out, read yesterday: left alone
    _save(store, "EEE", days=9, quarter="2026-Q4")   # already out, a week old: the usual reading, inside the limit
    _save(store, "FFF", days=8, quarter="2026-Q4")
    sectors = dict.fromkeys(("AAA", "BBB", "CCC", "DDD", "EEE", "FFF"), STEEL)
    out = sync_statements(store, sectors, get=_get, now=NOW, limit=1, sleep=lambda s: None, wait_for="2026-Q4")
    assert sorted(out) == ["AAA", "BBB", "CCC", "EEE"]


def test_a_ticker_whose_cash_flow_is_not_out_yet_is_still_read_every_night(tmp_path):
    store = StatementStore(tmp_path)
    _save(store, "AAA", days=1, quarter="2026-Q4", cfo=False)
    _save(store, "BBB", days=1, quarter="2026-Q4")
    out = sync_statements(store, dict.fromkeys(("AAA", "BBB"), STEEL), get=_get, now=NOW, limit=0, sleep=lambda s: None, wait_for="2026-Q4")
    assert list(out) == ["AAA"]


def test_outside_the_season_nothing_changes(tmp_path):
    store = StatementStore(tmp_path)
    _save(store, "AAA", days=1)
    assert sync_statements(store, {"AAA": STEEL}, get=_get, now=NOW, limit=8, sleep=lambda s: None) == {}


def test_the_cli_waits_for_the_quarter_of_the_day_in_hanoi(tmp_path, capsys):
    from investment_agent.cli import statements_sync
    (tmp_path / "market-symbols.txt").write_text("AAA\n", encoding="utf-8")
    store = StatementStore(tmp_path / "statements")
    for now, read in ((datetime(2027, 1, 9, 16, tzinfo=timezone.utc), {}), (datetime(2027, 1, 9, 18, tzinfo=timezone.utc), {"AAA": "ok"})):
        _save(store, "AAA", days=13)  # read on 09/01
        statements_sync(tmp_path, limit=8, get=_get, now=now, sleep=lambda s: None)
        assert json.loads(capsys.readouterr().out)["results"] == read  # 23:00 on the 9th, then 01:00 on the 10th


class _Provider:
    pace_seconds = 0

    def record(self, symbol, now):
        return {"symbol": symbol, "fetched_at": now.isoformat(), "source": "test", "years": {}, "annual": {}, "quarters": {"2026-Q4": {"npat": "100"}}}

    def fetch_closes(self, *a, **k):
        return []


@pytest.mark.parametrize("now, updated", [(NOW, ["AAA", "BBB"]), (datetime(2027, 6, 20, tzinfo=timezone.utc), [])])
def test_figures_are_rebuilt_the_same_night_a_new_quarter_is_stored(tmp_path, capsys, now, updated):
    from investment_agent.cli import fundamentals_sync
    (tmp_path / "market-symbols.txt").write_text("AAA\nBBB\nCCC\n", encoding="utf-8")
    out = FundamentalsStore(tmp_path / "fundamentals")
    for s, quarter in (("AAA", "2026-Q4"), ("BBB", "2026-Q4"), ("CCC", "2026-Q3")):
        _save(StatementStore(tmp_path / "statements"), s, days=0, quarter=quarter)
        out.save({"symbol": s, "fetched_at": (now - timedelta(days=1)).isoformat(), "years": {}, "annual": {}, "quarters": {"2026-Q3": {"npat": "1"}},
                  "latest_quarter_seen": {"quarter": "2026-Q3", "on": "2026-10-30"}})
    fundamentals_sync(tmp_path, limit=0, provider=_Provider(), now=now, sleep=lambda s: None)  # nobody else is a few days old
    assert json.loads(capsys.readouterr().out)["updated"] == updated
    if updated:
        assert out.read("AAA")["latest_quarter_seen"] == {"quarter": "2026-Q4", "on": "2027-01-22"}


def test_figures_are_rebuilt_the_same_night_the_years_cash_flow_comes(tmp_path, capsys):
    from investment_agent.cli import fundamentals_sync
    (tmp_path / "market-symbols.txt").write_text("AAA\nBBB\nCCC\n", encoding="utf-8")
    out = FundamentalsStore(tmp_path / "fundamentals")
    for s, stored, built in (("AAA", True, {"profit": "400"}), ("BBB", True, {"profit": "400", "cfo": "300"}), ("CCC", False, {"profit": "400"})):
        _save(StatementStore(tmp_path / "statements"), s, days=0, quarter="2026-Q4", cfo=stored)
        out.save({"symbol": s, "fetched_at": (NOW - timedelta(days=1)).isoformat(), "years": {}, "annual": {"2026": built}, "quarters": {"2026-Q4": {"npat": "1"}},
                  "latest_quarter_seen": {"quarter": "2026-Q4", "on": "2027-01-21"}})
    fundamentals_sync(tmp_path, limit=0, provider=_Provider(), now=NOW, sleep=lambda s: None)
    assert json.loads(capsys.readouterr().out)["updated"] == ["AAA"]  # BBB has it already, CCC's is not out


def test_tickers_with_a_new_quarter_use_the_nights_places_before_the_stale_ones(tmp_path):
    from investment_agent.market.fundamentals import sync_fundamentals
    from investment_agent.market.series import SeriesStore
    store = FundamentalsStore(tmp_path / "f")
    for s in ("AAA", "BBB", "CCC", "DDD"):
        store.save({"symbol": s, "fetched_at": (NOW - timedelta(days=9)).isoformat(), "years": {}, "annual": {}, "quarters": {}})

    def run(first, limit):
        return sync_fundamentals(FundamentalsStore(tmp_path / "f"), SeriesStore(tmp_path / "s"), ["AAA", "BBB", "CCC", "DDD"], provider=_Provider(),
                                 now=NOW - timedelta(days=30), limit=limit, max_age_days=-99, sleep=lambda s: None, first=first)["updated"]
    assert run(["CCC", "DDD"], 3) == ["CCC", "DDD", "AAA"]
    assert run(["CCC", "DDD"], 1) == ["CCC", "DDD"]  # every new quarter, even past the limit


def test_a_dropped_connection_waits_ten_seconds_not_the_minute_of_a_rate_limit(tmp_path):
    import httpx

    from investment_agent.market.fundamentals import sync_fundamentals
    from investment_agent.market.series import SeriesStore

    class Dropping(_Provider):
        asked = 0

        def record(self, symbol, now):
            self.asked += 1
            if self.asked == 1:
                raise httpx.ConnectTimeout("slow")
            return super().record(symbol, now)
    waits = []
    out = sync_fundamentals(FundamentalsStore(tmp_path / "f"), SeriesStore(tmp_path / "s"), ["AAA"], provider=Dropping(), now=NOW, limit=8, sleep=waits.append)
    assert out["updated"] == ["AAA"] and waits == [10]
