"""Kho giá Xu hướng follows dividends and splits (owner, 27/12/2026): the source rescales a ticker's whole past, the refresh read 60 days."""

import json
from datetime import date, datetime, timedelta

import pytest

from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore
from investment_agent.market.trend import _refresh
from investment_agent.market.trend_scale import out_of_scale, realign

TODAY = date(2026, 12, 25)
DAYS = [TODAY - timedelta(days=i) for i in range(599, -1, -1)]


def at(d):
    return datetime(d.year, d.month, d.day)


def source(factor, asked=None):
    def fetch(start, end=TODAY):
        if asked is not None:
            asked.append(start)
        return [(at(d), str(round(20 * factor, 3))) for d in DAYS if start <= d <= end]
    return fetch


def stored(tmp_path, factor=1.0, days=DAYS[:-1]):
    s = SeriesStore(tmp_path / "trend-sources")
    s.upsert("FPT-1d", [(at(d), str(20 * factor)) for d in days])
    return s


def refresh(s, fetch, **kw):
    _refresh(s, "FPT-1d", fetch, today=TODAY, full=2920, refresh=60, enough=400, pause=0, **{"rescaled": True, **kw})


def test_a_past_rescaled_by_the_source_is_read_again_whole(tmp_path):
    s, asked = stored(tmp_path), []
    refresh(s, source(0.5, asked))
    assert asked == [TODAY - timedelta(days=60), DAYS[0]]
    assert {v for _, v in s.read("FPT-1d")} == {10.0} and len(s.read("FPT-1d")) == 600


def test_an_unchanged_past_is_not_read_again(tmp_path):
    s, asked = stored(tmp_path), []
    refresh(s, source(1.0, asked))
    assert asked == [TODAY - timedelta(days=60)] and len(s.read("FPT-1d")) == 600


def test_an_index_or_a_coin_is_never_rescaled(tmp_path):
    s, asked = stored(tmp_path), []
    refresh(s, source(0.5, asked), rescaled=False)
    assert len(asked) == 1


def test_the_last_stored_close_alone_may_differ(tmp_path):
    s, asked = stored(tmp_path), []
    s.upsert("FPT-1d", [(at(DAYS[-2]), "19")])  # kept before the session's last match
    refresh(s, source(1.0, asked))
    assert len(asked) == 1 and s.read("FPT-1d")[-2][1] == 20.0


def test_a_whole_read_that_comes_back_short_keeps_what_is_stored_and_says_so(tmp_path):
    s = stored(tmp_path)
    with pytest.raises(ValueError):
        refresh(s, lambda start, end=TODAY: [p for i, p in enumerate(source(0.5)(start)) if i < 5 or i > 300 or len(source(0.5)(start)) < 100])
    assert {v for _, v in s.read("FPT-1d")} == {20.0}


def test_scale_is_told_apart_from_rounding_and_from_a_few_odd_sessions():
    a = [(at(d), 20.0) for d in DAYS]
    same = [[d.isoformat(), "20.01"] for d in DAYS]
    assert not out_of_scale(a, same)
    assert not out_of_scale(a, [*same[:-3], *[[d.isoformat(), "25"] for d in DAYS[-3:]]])
    assert out_of_scale(a, [[d.isoformat(), "18.4" if i < 300 else "20"] for i, d in enumerate(DAYS)])
    assert not out_of_scale(a, [])


def test_every_night_the_series_out_of_scale_with_the_long_store_are_read_again(tmp_path):
    s = stored(tmp_path, days=DAYS)
    s.upsert("AAA-1d", [(at(d), "20") for d in DAYS])
    s.upsert("VNINDEX-1d", [(at(d), "1000") for d in DAYS])
    s.upsert("DXY-ecb-1d", [(at(d), "100") for d in DAYS])  # not a ticker
    long = PriceHistoryStore(tmp_path)
    long.save("FPT", {"closes": [[d.isoformat(), "10" if i < 500 else "20"] for i, d in enumerate(DAYS)]})
    long.save("AAA", {"closes": [[d.isoformat(), "20"] for d in DAYS]})
    asked = []
    out = realign(tmp_path, fetch=lambda symbol, start, end: asked.append(symbol) or source(0.5)(start, end), today=TODAY, sleep=lambda x: None)
    assert asked == ["FPT"] and out == {"checked": 2, "reloaded": 1, "failed": {}, "left": 0}
    assert {v for _, v in s.read("FPT-1d")} == {10.0}


def test_a_ticker_that_fails_is_counted_and_the_night_has_a_limit(tmp_path):
    s = SeriesStore(tmp_path / "trend-sources")
    for sym in ("AAA", "BBB", "CCC"):
        s.upsert(f"{sym}-1d", [(at(d), "20") for d in DAYS])
        PriceHistoryStore(tmp_path).save(sym, {"closes": [[d.isoformat(), "10"] for d in DAYS]})

    def fetch(symbol, start, end):
        if symbol == "AAA":
            raise OSError("offline")
        return source(0.5)(start, end)
    assert realign(tmp_path, fetch=fetch, today=TODAY, sleep=lambda x: None, limit=2) == {"checked": 3, "reloaded": 1, "failed": {"AAA": "OSError"}, "left": 1}


def test_the_price_history_step_realigns_after_its_own_run(tmp_path, capsys):
    from investment_agent.cli import price_history_sync
    stored(tmp_path, days=DAYS)
    PriceHistoryStore(tmp_path).save("FPT", {"closes": [[d.isoformat(), "10"] for d in DAYS], "fetched_at": "2026-12-25T13:00:00+00:00"})
    price_history_sync(tmp_path, get=lambda u: json.dumps({"data": []}), now=datetime.fromisoformat("2026-12-25T13:30:00+00:00"),
                       fetch=lambda symbol, start, end: source(0.5)(start, end), sleep=lambda x: None)
    assert json.loads(capsys.readouterr().out)["trend_scale"] == {"checked": 1, "reloaded": 1, "failed": {}, "left": 0}


def older(tmp_path, first=100):
    """Closes from before the source begins (session `first`), all on the scale of the day they were read."""
    s = stored(tmp_path)
    return s, lambda start, end=TODAY: [(at(d), str(round((20 + i % 7) * 0.5, 3))) for i, d in enumerate(DAYS) if i >= first and d >= start]


def test_closes_older_than_the_source_follow_the_one_factor_the_common_sessions_show(tmp_path):
    s, fetch = older(tmp_path)
    s.replace("FPT-1d", [(at(d), str(20 + i % 7)) for i, d in enumerate(DAYS)])
    refresh(s, fetch)
    assert [v for _, v in s.read("FPT-1d")] == [(20 + i % 7) * 0.5 for i in range(600)]


def test_without_one_factor_the_stored_closes_stay_and_it_is_said(tmp_path):
    s, fetch = older(tmp_path)
    before = [(at(d), str(20 + i % 5)) for i, d in enumerate(DAYS)]
    s.replace("FPT-1d", before)
    with pytest.raises(ValueError):
        refresh(s, fetch)
    assert [v for _, v in s.read("FPT-1d")] == [float(v) for _, v in before]
