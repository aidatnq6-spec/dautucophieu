"""Phân kỳ MACD tuần (DHE cao cấp, Bài 02, spec 2026-12-28-phan-ky-macd-tuan-design.md)."""

from datetime import date, datetime, timedelta

from investment_agent.domain.macd_divergence import divergent, moments, story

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
    assert got["high"] is None and [round(p["price"]) for p in low["points"]] == [60, 58] and low["points"][1]["macd"] > low["points"][0]["macd"]
    assert low["confirm"]["price"] == "75.00" and low["passed"] is None
    assert all(date.fromisoformat(t).weekday() == 0 for p in low["points"] for t in (p["t"], p["macd_t"])) and date.fromisoformat(low["confirm"]["t"]).weekday() == 0
    more = rows + [(rows[-1][0] + timedelta(days=7), 76.0)]
    assert story(more, now + timedelta(days=9))["low"]["passed"] == more[-1][0].isoformat()
    under = rows + [(rows[-1][0] + timedelta(days=7), 57.0)]
    assert story(under, now + timedelta(days=9))["low"] is None
