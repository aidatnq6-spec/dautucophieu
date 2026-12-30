"""Phân kỳ MACD tuần (DHE cao cấp, Bài 02, spec 2026-12-28-phan-ky-macd-tuan-design.md)."""

from datetime import date, datetime, timedelta

from investment_agent.domain.macd_divergence import KINDS, divergent, moments, stories, story

ENDS = list(range(4, 100, 5))  # twenty weeks of five sessions
HIGHS = [{"kind": "high", "at": 22, "price": 20.0, "known": 26}, {"kind": "low", "at": 40, "price": 15.0, "known": 44}, {"kind": "high", "at": 62, "price": 21.0, "known": 66}]
LOWS = [{"kind": "low", "at": 22, "price": 20.0, "known": 26}, {"kind": "high", "at": 40, "price": 25.0, "known": 44}, {"kind": "low", "at": 62, "price": 19.0, "known": 66}]


def line(**at):
    out = [0.0] * 20
    for k, v in at.items():
        out[int(k[1:])] = v
    return out


def test_a_pair_is_judged_on_the_weeks_finished_by_the_session_asked():
    late = line(w4=2.0, w12=1.0, w13=3.0)
    assert divergent(HIGHS[0], HIGHS[2], ENDS, late, 66) == (4, 12)      # week 13 ends at session 69
    assert divergent(HIGHS[0], HIGHS[2], ENDS, late, 69) is None
    assert divergent(LOWS[0], LOWS[2], ENDS, line(w4=-2.0, w12=-1.0), 66) == (4, 12)
    assert divergent({**HIGHS[0], "price": 22.0}, HIGHS[2], ENDS, late, 66) is None   # the later high is lower


def test_the_level_between_confirms_from_the_session_the_pair_is_known():
    closes = [18.0] * 100
    closes[22], closes[62] = 20.0, 21.0
    closes[64] = 14.0   # under the low before the high is known
    got = moments(closes, ENDS, line(w4=2.0, w12=1.0), HIGHS)
    assert got == {"high": [66], "high_passed": [66], "low": [], "low_passed": []}
    closes[64], closes[75] = 18.0, 14.9
    assert moments(closes, ENDS, line(w4=2.0, w12=1.0), HIGHS)["high_passed"] == [75]
    closes = [21.0] * 100
    closes[80] = 25.1
    assert moments(closes, ENDS, [-2.0] * 7 + [-1.0] * 13, LOWS) == {"high": [], "high_passed": [], "low": [66], "low_passed": [80]}


def path():
    """A fall to 60, a rise, a slow fall under 60, a turn: the second low comes on a weaker weekly MACD."""
    legs, out = [(200, 100), (30, 60), (40, 75), (60, 58), (8, 65)], [100.0]
    for n, to in legs:
        a = out[-1]
        out += [a + (to - a) * k / n for k in range(1, n + 1)]
    days = [d for i in range(600) if (d := date(2025, 1, 6) + timedelta(days=i)).weekday() < 5][:len(out)]
    return list(zip(days, out))


def test_the_newest_pair_is_told_with_its_weeks_and_confirm_level_until_the_price_passes_the_second_low():
    rows = path()
    now = datetime.combine(rows[-1][0], datetime.min.time()) + timedelta(days=7)
    got = story(rows, now)
    low = got["low"]
    assert got["high"] is None and [round(p["price"]) for p in low["points"]] == [60, 58] and low["points"][1]["value"] > low["points"][0]["value"]
    assert low["confirm"]["price"] == "75.00" and low["passed"] is None
    assert all(date.fromisoformat(t).weekday() == 0 for p in low["points"] for t in (p["t"], p["value_t"])) and date.fromisoformat(low["confirm"]["t"]).weekday() == 0
    more = rows + [(rows[-1][0] + timedelta(days=7), 76.0)]
    assert story(more, now + timedelta(days=9))["low"]["passed"] == more[-1][0].isoformat()
    under = rows + [(rows[-1][0] + timedelta(days=7), 57.0)]
    assert story(under, now + timedelta(days=9))["low"] is None


def test_rsi_has_to_differ_by_more_than_two_points_and_a_daily_line_is_looked_at_three_bars_on():
    assert divergent(HIGHS[0], HIGHS[2], ENDS, line(w4=60.0, w12=58.0), 99, least=2) is None
    assert divergent(HIGHS[0], HIGHS[2], ENDS, line(w4=60.0, w12=57.9), 99, least=2) == (4, 12)
    late = line(w4=3.0, w12=1.0, w15=2.0)
    assert divergent(HIGHS[0], HIGHS[2], ENDS, late, 99) == (4, 12) and divergent(HIGHS[0], HIGHS[2], ENDS, late, 99, after=3) == (4, 15)


def test_the_same_pair_is_read_on_each_line_with_the_times_of_its_own_chart():
    """Mã có phân kỳ (spec 2026-12-28-ma-co-phan-ky-design.md)."""
    rows = [(d, c + 0.6 * (k % 2)) for k, (d, c) in enumerate(path())]  # some up days, or the daily RSI stays at nought
    now = datetime.combine(rows[-1][0], datetime.min.time()) + timedelta(days=7)
    got = stories(rows, now)
    assert list(got) == list(KINDS) and got["macd-week"] == story(rows, now) and all(v["high"] is None for v in got.values())
    for kind, two in got.items():
        low = two["low"]
        assert low and 75 <= float(low["confirm"]["price"]) < 76 and low["points"][1]["value"] > low["points"][0]["value"]
        times = [date.fromisoformat(p["t"]) for p in low["points"]]
        assert all(t.weekday() == 0 for t in times) if kind.endswith("week") else [p["t"] for p in low["points"]] == [p["on"] for p in low["points"]]


def test_the_board_lists_the_watched_waiting_for_confirm_then_the_ones_just_past_it(tmp_path):
    """Mã có phân kỳ (28/12/2026)."""
    from investment_agent.market.divergence_board import divergence_board
    from investment_agent.market.price_history import PriceHistoryStore
    rows = path()
    day = lambda k: rows[-1][0] + timedelta(days=k)  # noqa: E731
    later = [day(k) for k in range(1, 60) if day(k).weekday() < 5][:30]
    save = lambda s, closes: PriceHistoryStore(tmp_path).save(s, {"closes": [[d.isoformat(), str(c)] for d, c in closes]})  # noqa: E731
    save("WAIT", rows + [(d, 70.0) for d in later])
    save("NEAR", rows + [(d, 74.0) for d in later])
    save("PAST", rows + [(d, 70.0 if k < 25 else 76.0) for k, d in enumerate(later)])
    save("LONG", rows + [(d, 70.0 if k < 5 else 76.0) for k, d in enumerate(later)])
    save("NONE", [(d, 100.0) for d, _ in rows] + [(d, 100.0) for d in later])
    save("LATE", rows)
    now = datetime.combine(later[-1], datetime.min.time()) + timedelta(hours=20)
    board = divergence_board(tmp_path, ["WAIT", "PAST", "LONG", "NONE", "LATE", "GONE", "NEAR"], now)
    got = board["kinds"]["macd-week"]
    assert board["kinds"]["rsi-week"]["waiting"][0]["points"][0]["value"] < 50
    assert [r["symbol"] for r in got["waiting"]] == ["NEAR", "WAIT"] and [r["symbol"] for r in got["passed"]] == ["PAST"]
    near, past = got["waiting"][0], got["passed"][0]
    assert (near["kind"], near["close"], near["confirm"]["price"], round(near["gap"], 4)) == ("low", 74.0, "75.00", round(75 / 74 - 1, 4))
    assert (past["passed"], past["sessions"]) == (later[25].isoformat(), 4)   # four sessions after the one that passed it
    assert (got["older"], board["missing"], board["checked"], board["date"]) == (["LONG"], ["LATE", "GONE"], 5, later[-1].isoformat())
    assert divergence_board(tmp_path, [], now) == {"date": None, "checked": 0, "missing": [],
        "kinds": {k: {"waiting": [], "passed": [], "older": []} for k in [*KINDS, "macd-hour", "rsi-hour"]}, "hours": {"bar": None, "checked": 0, "missing": []}}


def test_the_board_reads_the_stored_hourly_candles_apart_from_the_daily_closes(tmp_path):
    """Phân kỳ 1 giờ in Mã có phân kỳ (30/12/2026): their own newest candle, their own missing tickers, and 20 candles rather than 20 sessions."""
    from datetime import timezone

    from investment_agent.market.divergence_board import divergence_board
    from investment_agent.market.hour_store import HourStore
    from investment_agent.market.price_history import PriceHistoryStore
    prices = [c + 0.6 * (k % 2) for k, (_, c) in enumerate(path())]
    days = [d for k in range(400) if (d := date(2026, 7, 1) + timedelta(days=k)).weekday() < 5]
    hours = [datetime(d.year, d.month, d.day, h, tzinfo=timezone.utc) for d in days for h in (9, 10, 11, 13, 14)]
    n = -(-(len(prices) + 30) // 5) * 5   # whole sessions, so the newest candle is one of 14:00
    lead = [prices[0]] * (n - 30 - len(prices))

    def save(symbol, tail, drop=0):
        bars = [{"t": int(t.timestamp()), **{k: str(c) for k in "ohlc"}} for t, c in zip(hours, lead + prices + tail)]
        HourStore(tmp_path).save(symbol, bars[:len(bars) - drop], datetime.now(timezone.utc))
    save("WAIT", [70.0] * 30)
    save("PAST", [70.0] * 25 + [76.5] * 5)
    save("LONG", [70.0] * 5 + [76.5] * 25)
    save("THIN", [70.0] * 30, drop=1)    # no trade in the last hour: still of the newest session
    save("LATE", [70.0] * 30, drop=5)
    PriceHistoryStore(tmp_path).save("WAIT", {"closes": [["2026-07-01", "70.0"]]})
    newest = hours[n - 1].replace(tzinfo=None)
    now = newest + timedelta(hours=6)
    board = divergence_board(tmp_path, ["WAIT", "PAST", "LONG", "THIN", "LATE", "GONE"], now)
    assert board["hours"] == {"bar": newest.isoformat(), "checked": 4, "missing": ["LATE", "GONE"]}
    assert (board["date"], board["checked"]) == ("2026-07-01", 1)
    got = board["kinds"]["macd-hour"]
    assert [r["symbol"] for r in got["waiting"]] == ["THIN", "WAIT"] and got["older"] == ["LONG"]
    assert [(r["symbol"], r["sessions"], r["passed"]) for r in got["passed"]] == [("PAST", 4, hours[n - 5].replace(tzinfo=None).isoformat())]
    assert isinstance(got["waiting"][0]["confirm"]["t"], int)
    # the candle still trading is left out
    early = divergence_board(tmp_path, ["WAIT"], newest + timedelta(minutes=30))
    assert early["hours"]["bar"] == hours[n - 2].replace(tzinfo=None).isoformat()
