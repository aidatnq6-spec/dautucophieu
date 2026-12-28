from datetime import date, timedelta
from decimal import Decimal

import pytest

from investment_agent.market.indicators import rsi
from investment_agent.market.old_levels import breaks_board, ticker_breaks
from investment_agent.market.price_history import PriceHistoryStore

BASE = [100.0] * 5 + [120.0, 105.0] + [110.0] * 20   # an old high of 120, then a low of 105


def series(levels):
    return [((date(2026, 9, 1) + timedelta(days=i)).isoformat(), v) for i, v in enumerate(levels)]


def bars(closes, high=None, volume=None, scale=1000):
    """The price store in đồng, on whatever scale it was read at."""
    out = []
    for d, c in closes:
        out.append((date.fromisoformat(d), Decimal(str((high or {}).get(d, c) * scale)), Decimal(str(c * scale)), Decimal(str(c * scale)), (volume or {}).get(d, 100)))
    return out


def test_a_close_past_the_old_high_is_told_with_its_volume_and_where_the_price_is_now():
    closes = series([*BASE, 123.0, 118.0])
    on = closes[-2][0]
    (row,) = ticker_breaks(closes, bars(closes, volume={on: 250}))
    assert (row["kind"], row["how"], row["on"], row["level"], row["level_on"], row["ago"], row["volume_ratio"]) == ("high", "close", on, 120.0, closes[5][0], 1, 2.5)
    assert row["holds"] is False and row["away"] == pytest.approx(118 / 120 - 1, abs=1e-4)


def test_a_close_past_an_old_high_has_two_marks_from_the_fall_before_it():
    closes = series([*BASE, 123.0, 128.0, 126.0])   # 120 down to 105: a range of 15
    (row,) = ticker_breaks(closes, bars(closes))
    assert row["range"] == {"base": 105.0, "base_lost": False, "marks": [{"times": 0.5, "price": 127.5, "reached": closes[-2][0]}, {"times": 1.0, "price": 135.0, "reached": None}]}
    fell = series([*BASE, 123.0, 104.0])
    rows = {r["kind"]: r for r in ticker_breaks(fell, bars(fell))}
    assert rows["high"]["range"]["base_lost"] is True


def test_a_close_under_two_lows_on_one_level_names_both_days():
    """Đáy đôi (DHE cao cấp, Bài 05, 28/12/2026)."""
    closes = series([120.0, 100.0, 115.0, 101.0, 113.0, 112.0, 99.0])
    (row,) = [r for r in ticker_breaks(closes, bars(closes)) if r["kind"] == "low"]
    assert (row["level"], row["double"]) == (100.0, [closes[1][0], closes[3][0]])
    one = series([120.0, 100.0, 115.0, 106.0, 118.0, 112.0, 99.0])
    assert [r["double"] for r in ticker_breaks(one, bars(one)) if r["kind"] == "low"] == [None]


def test_a_wick_alone_is_told_apart_even_when_the_price_store_is_on_an_older_scale():
    closes = series([*BASE, 118.0, 117.0])
    on = closes[-2][0]
    assert [(r["how"], r["on"]) for r in ticker_breaks(closes, bars(closes, high={on: 121.0}, scale=2000))] == [("wick", on)]
    assert ticker_breaks(closes, []) == []   # no day's range on file: nothing is said


def test_a_break_carries_the_rsi_of_its_own_session_and_none_with_too_few_closes():
    closes = series([*BASE, 123.0, 118.0])
    (row,) = ticker_breaks(closes, bars(closes))
    assert row["rsi"] == int(rsi([c for _, c in closes])[-2] + 0.5) and row["rsi"] != int(rsi([c for _, c in closes])[-1] + 0.5)
    short = series([100.0, 120.0, 105.0, 116.0, 123.0])
    assert {r["rsi"] for r in ticker_breaks(short, bars(short))} == {None}


def test_a_low_lost_and_a_break_older_than_the_window():
    closes = series([*BASE, 116.0, 104.0])   # 116 is 10% over 105, so the low is known
    (row,) = ticker_breaks(closes, bars(closes))
    assert (row["kind"], row["how"], row["holds"], row["range"]) == ("low", "close", True, None)
    old = series([*BASE, 123.0] + [122.0] * 25)
    assert ticker_breaks(old, bars(old)) == []


def test_the_board_names_tickers_without_the_newest_session(tmp_path):
    closes = series([*BASE, 123.0])
    store = PriceHistoryStore(tmp_path)
    store.save("AAA", {"closes": [[d, str(v)] for d, v in closes]})
    store.save("OLD", {"closes": [[d, str(v)] for d, v in closes[:-1]]})
    out = breaks_board(tmp_path, ["AAA", "OLD", "NONE"], lambda s: bars(closes))
    assert (out["date"], out["checked"], out["missing"]) == (closes[-1][0], 1, ["OLD", "NONE"]) and [r["symbol"] for r in out["rows"]] == ["AAA"]
    assert breaks_board(tmp_path, [], lambda s: [])["date"] is None
