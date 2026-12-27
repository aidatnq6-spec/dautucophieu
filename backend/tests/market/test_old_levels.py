from datetime import date, timedelta
from decimal import Decimal

import pytest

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


def test_a_wick_alone_is_told_apart_even_when_the_price_store_is_on_an_older_scale():
    closes = series([*BASE, 118.0, 117.0])
    on = closes[-2][0]
    assert [(r["how"], r["on"]) for r in ticker_breaks(closes, bars(closes, high={on: 121.0}, scale=2000))] == [("wick", on)]
    assert ticker_breaks(closes, []) == []   # no day's range on file: nothing is said


def test_a_low_lost_and_a_break_older_than_the_window():
    closes = series([*BASE, 116.0, 104.0])   # 116 is 10% over 105, so the low is known
    (row,) = ticker_breaks(closes, bars(closes))
    assert (row["kind"], row["how"], row["holds"]) == ("low", "close", True)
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
