"""Nhịp chỉnh (DHE cao cấp, Bài 03, spec 2026-12-28-nhip-chinh-design.md)."""

from datetime import date, timedelta

from investment_agent.domain.pullback import averages, dips, ema, heiken, now_of


def candles(closes, wick=0.2):
    opens = [closes[0], *closes[:-1]]
    return opens, [max(o, c) + wick for o, c in zip(opens, closes)], [min(o, c) - wick for o, c in zip(opens, closes)], closes


RISE = [50 + 0.5 * i for i in range(80)]   # MA30 trails by some 7, EMA6 by 1.25
SHALLOW = [87.5, 86.0, 86.0, 87.5, 89.5, 91.0]
DEEP = [86.0, 82.0, 79.0, 80.0, 84.0, 88.0, 91.0]


def test_a_heiken_ashi_candle_opens_half_way_through_the_one_before():
    assert heiken([10, 11], [12, 13], [9, 10], [11, 12]) == ([10.5, 10.5], [10.5, 11.5])
    assert ema([1.0, 3.0], 3) == [1.0, 2.0]


def test_a_dip_is_told_by_the_deepest_average_its_wicks_touched_and_ends_at_the_first_green_candle():
    small = dips(*candles(RISE + SHALLOW))[-1]
    assert small["depth"] == "near" and small["from"] >= 80 and small["end"] is not None and small["base_at"] is None
    deep = dips(*candles(RISE + DEEP))[-1]
    assert deep["depth"] == "base" and deep["end"] is not None and deep["from"] < deep["base_at"] < deep["end"]
    assert dips(*candles(RISE)) == []
    assert dips(*candles([200 - x for x in RISE + DEEP])) == []   # no dip where the averages are not stacked up


def test_the_newest_session_says_whether_the_dip_still_runs_and_where_the_base_is():
    days = [date(2026, 1, 1) + timedelta(days=i) for i in range(100)]
    of = lambda closes: now_of(list(zip(days, *candles(closes))))  # noqa: E731
    calm = of(RISE)
    assert (calm["order"], calm["dip"], calm["green"], calm["base"]) == ("up", None, True, round(sum(RISE[-30:]) / 30, 2))
    running = of(RISE + DEEP[:3])
    assert running["dip"]["depth"] == "base" and running["dip"]["end"] is None and not running["green"]
    assert running["dip"]["base_at"] in {d.isoformat() for d in days[80:83]}
    ended = of(RISE + DEEP)
    assert ended["dip"]["end"] is not None and ended["dip"]["sessions"] <= 4
    assert of(RISE + SHALLOW + [92 + 0.5 * i for i in range(12)])["dip"] is not None   # told for twenty sessions after it ended
    down = of([200 - x for x in RISE])
    assert (down["order"], down["dip"]) == ("down", None) and of(RISE[:29]) is None


def test_a_fall_tells_its_bounce_as_a_rise_tells_its_dip():
    days = [date(2026, 1, 1) + timedelta(days=i) for i in range(100)]
    turned = lambda closes: now_of(list(zip(days, *candles([200 - x for x in closes]))))  # noqa: E731
    calm, running, ended = turned(RISE), turned(RISE + DEEP[:3]), turned(RISE + SHALLOW)
    assert (calm["order"], calm["dip"], calm["bounce"]) == ("down", None, None)
    assert running["bounce"]["depth"] == "base" and running["bounce"]["end"] is None and running["green"] and running["dip"] is None
    assert ended["bounce"]["depth"] == "near" and ended["bounce"]["base_at"] is None and ended["bounce"]["sessions"] <= 4 and not ended["green"]
    assert now_of(list(zip(days, *candles(RISE + DEEP))))["bounce"] is None


def test_a_fall_is_as_old_as_its_first_full_order_since_the_last_rise():
    days = [date(2026, 1, 1) + timedelta(days=i) for i in range(300)]
    of = lambda closes: now_of(list(zip(days, *candles(closes))))  # noqa: E731
    top, down = RISE[-1], [RISE[-1] - 0.7 * i for i in range(1, 41)]
    first = next(k for k in range(1, 41) if of(RISE + down[:k])["order"] == "down")
    now = of(RISE + down)
    assert now["fall"] == {"from": days[80 + first - 1].isoformat(), "sessions": 40 - first + 1, "whole": True}
    mixed = of(RISE + down + [down[-1] + 1.5 * i for i in range(1, 6)])
    assert mixed["order"] is None and mixed["fall"]["from"] == now["fall"]["from"] and mixed["fall"]["sessions"] == now["fall"]["sessions"] + 5   # a bounce does not end it
    assert of(RISE)["fall"] is None and of(RISE + down + [top + i for i in range(40)])["fall"] is None
    assert of([200 - x for x in RISE])["fall"]["whole"] is False   # no rise read before it: at least this old


def test_a_bounce_of_an_earlier_fall_is_not_told_again():
    days = [date(2026, 1, 1) + timedelta(days=i) for i in range(400)]
    closes = [100 - 0.5 * i for i in range(60)] + [70 + 2.0 * i for i in range(1, 13)]
    now = now_of(list(zip(days, *candles(closes))))
    assert now["order"] == "up" and (now["fall"], now["bounce"]) == (None, None)


def test_the_averages_need_their_sessions():
    fast, middle, base = averages([1.0] * 30)
    assert fast[16] is None and fast[17] == 1.0 and middle[8] is None and base[28] is None and base[29] == 1.0


def test_the_rsi_lows_of_the_dips_before_stand_beside_the_running_one():
    """Elliott, Bài 22: dips of one degree fall back to a like RSI."""
    from investment_agent.market.indicators import rsi
    days = [date(2024, 1, 1) + timedelta(days=i) for i in range(900)]
    closes = list(RISE)
    while len(closes) < 600:                                            # a rise with a dip of a changing depth every thirty sessions
        top, cut = closes[-1], 0.03 + 0.01 * (len(closes) % 4)
        closes += [top * (1 - cut * k / 4) for k in range(1, 5)] + [top * (1 - cut) + (top * 1.08 - top * (1 - cut)) * k / 26 for k in range(1, 27)]
    of = lambda n: now_of(list(zip(days, *candles(closes[:n]))))  # noqa: E731
    strength, found = rsi(closes), dips(*candles(closes))
    done = [d for d in found if d["end"] is not None]
    low = lambda d: round(min(strength[d["from"]:d["end"] + 1]), 1)  # noqa: E731
    got = of(len(closes))["lows"]
    assert len(done) >= 8 and got["count"] == len(done) and got["running"] is None
    assert got["past"] == [{"from": days[d["from"]].isoformat(), "end": days[d["end"]].isoformat(), "low": low(d)} for d in done[:-6:-1]]
    every = sorted(low(d) for d in done)
    assert every[0] <= got["usual"][0] <= every[len(every) // 2] <= got["usual"][1] <= every[-1] and got["usual"][0] < got["usual"][1]
    inside = done[-1]["from"] + 2
    running = of(inside)["lows"]
    assert running["running"] == round(min(strength[done[-1]["from"]:inside]), 1) and running["count"] == len(done) - 1
    assert of(done[3]["end"] + 1)["lows"]["usual"] is None              # four dips are too few for a usual range
    assert of(80)["lows"] == {"running": None, "past": [], "count": 0, "usual": None}
