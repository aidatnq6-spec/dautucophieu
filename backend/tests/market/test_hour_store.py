"""Kho nến giờ (Elliott, Bài 10, bước 3; spec 2026-10-25-xu-huong-design.md): VNDirect keeps about six months of hourly candles, so each session is
stored; the older ones follow the source's scale after a dividend."""

from datetime import date, datetime, timedelta, timezone

import pytest

from investment_agent.market.hour_store import HourError, HourStore, joined, sync_hours

VN = timezone(timedelta(hours=7))
TODAY = date(2026, 12, 29)
NOW = datetime(2026, 12, 29, 15, 35, tzinfo=VN)


def sessions(n, end=TODAY):
    days, d = [], end
    while len(days) < n:
        if d.weekday() < 5:
            days.insert(0, d)
        d -= timedelta(days=1)
    return days


def hours(days, price=50.0, step=0.1):
    out = []
    for k, d in enumerate(days):
        for h in (9, 10, 11, 13, 14):
            v = price + k * step
            out.append({"time": datetime(d.year, d.month, d.day, h), "open": v, "high": v + 0.2, "low": v - 0.2, "close": v, "volume": 10})
    return out


class Source:
    """Hourly and daily candles of one scale, from the day `since`; `broken` tickers raise."""
    def __init__(self, days, *, factor=1.0, broken=(), since=date.min):
        self.days, self.factor, self.broken, self.since, self.asked = days, factor, broken, since, []

    def __call__(self, symbol, interval, start, end, index):
        self.asked.append((symbol, interval))
        if symbol in self.broken:
            raise ConnectionError("down")
        rows = [{**r, **{k: round(r[k] * self.factor, 2) for k in ("open", "high", "low", "close")}} for r in hours(self.days) if r["time"].date() >= self.since]
        return rows if interval == "1H" else [{**r, "time": datetime(r["time"].year, r["time"].month, r["time"].day)} for r in rows if r["time"].hour == 9]


def sync(tmp_path, source, rows=(("FPT", False),), today=TODAY, now=NOW, waits=None):
    return sync_hours(tmp_path, list(rows), source, today=today, now=now, pause=65, sleep=(waits if waits is not None else []).append)


def test_the_candles_of_every_ticker_are_kept_and_read_back_as_closes(tmp_path):
    assert sync(tmp_path, Source(sessions(20)), [("FPT", False), ("VNINDEX", True)]) == {}
    points = HourStore(tmp_path).closes("FPT")
    assert len(points) == 100 and points[-1] == (datetime(2026, 12, 29, 14, tzinfo=VN), 51.9)
    assert HourStore(tmp_path).read("FPT")["bars"][0].keys() == {"t", "o", "h", "l", "c", "v"} and HourStore(tmp_path).closes("HPG") == []


def test_a_ticker_that_already_has_the_session_is_not_asked_again(tmp_path):
    sync(tmp_path, Source(sessions(20)))
    again = Source(sessions(20))
    assert sync(tmp_path, again) == {} and again.asked == []


def test_sessions_the_source_no_longer_has_stay(tmp_path):
    days = sessions(60)
    sync(tmp_path, Source(days[:-1]), today=days[-2], now=NOW - timedelta(days=1))
    assert sync(tmp_path, Source(days, since=days[20])) == {}
    points = HourStore(tmp_path).closes("FPT")
    assert len(points) == 300 and points[0][0].date() == days[0] and points[0][1] == 50.0


def test_after_a_dividend_the_older_sessions_take_the_new_scale(tmp_path):
    days = sessions(60)
    sync(tmp_path, Source(days[:-1]), today=days[-2], now=NOW - timedelta(days=1))
    later_rows = {r["time"]: r["close"] for r in Source(days, factor=0.9)("FPT", "1H", None, None, False)}
    assert sync(tmp_path, Source(days, factor=0.9, since=days[20])) == {}
    points = HourStore(tmp_path).closes("FPT")
    assert len(points) == 300 and all(abs(v - later_rows[t.replace(tzinfo=None)]) < 0.02 for t, v in points)


def bar(t, c, v=5):
    return {"t": t, "o": str(c), "h": str(c), "l": str(c), "c": str(c), "v": v}


def test_older_candles_not_one_factor_away_are_refused_and_what_is_stored_stays():
    old, new = [bar(t, 50 + t % 3) for t in range(100)], [bar(t, 50 + (t + 1) % 3) for t in range(20, 120)]
    with pytest.raises(HourError):
        joined(old, new, [])


def test_a_young_ticker_with_nothing_older_to_carry_needs_no_common_past():
    assert [b["t"] for b in joined([bar(t, 50) for t in range(5)], [bar(t, 40) for t in range(6)], [])] == list(range(6))


def test_two_runs_with_a_hole_between_are_never_joined():
    assert [b["t"] for b in joined([bar(1, 50), bar(2, 50)], [bar(9, 60)], [])] == [9]


def test_a_session_found_off_its_daily_candle_does_not_come_back_from_the_store():
    day = 86400
    old, new = [bar(t * 3600, 50) for t in range(9, 80)], [bar(t * 3600, 50) for t in range(9, 80) if t // 24 != 1] + [bar(4 * day, 50)]
    assert all(b["t"] // day != 1 for b in joined(old, new, ["1970-01-02"]))


def test_a_failing_ticker_is_tried_once_more_and_told_while_the_others_are_kept(tmp_path):
    waits, source = [], Source(sessions(20), broken=("HPG",))
    assert sync(tmp_path, source, [("FPT", False), ("HPG", False)], waits=waits) == {"HPG": "error:ConnectionError"}
    assert waits == [65] and source.asked.count(("HPG", "1H")) == 2 and HourStore(tmp_path).closes("FPT")


def test_a_source_that_is_down_is_given_up_after_a_few_tickers(tmp_path):
    names = [f"A{i:02}" for i in range(60)]
    source = Source(sessions(20), broken=names)
    assert len(sync(tmp_path, source, [(n, False) for n in names])) == 60
    assert len(source.asked) <= 2 * 12  # eight failures in a row, and those already on their way


def test_no_candles_at_all_is_a_gap_not_an_error(tmp_path):
    assert sync(tmp_path, lambda *a: []) == {} and HourStore(tmp_path).closes("FPT") == []
