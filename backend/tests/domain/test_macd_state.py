from datetime import date, datetime, timedelta

from investment_agent.domain.macd_state import case_now, month_rising, month_spells, months

NOW = datetime(2030, 1, 15, 16)


def days(levels, last=date(2029, 12, 31)):
    """One close each weekday up to `last`."""
    out, d = [], last
    for v in reversed(levels):
        while d.weekday() > 4:
            d -= timedelta(days=1)
        out.append((d, float(v)))
        d -= timedelta(days=1)
    return out[::-1]


def test_the_running_month_is_left_out():
    rows = [(date(2029, 11, 30), 1.0), (date(2029, 12, 3), 2.0), (date(2029, 12, 28), 3.0)]
    assert [(m, v) for _, m, v in months(rows, NOW)] == [(date(2029, 11, 1), 1.0), (date(2029, 12, 1), 3.0)]
    assert [m for _, m, _ in months(rows, datetime(2029, 12, 28, 16))] == [date(2029, 11, 1)] and months([], NOW) == []


def test_the_case_and_the_day_it_began():
    rows = days([100 * 1.01 ** i for i in range(80)] + [218 - 6 * i for i in range(1, 4)])   # an ever faster rise, then three falls
    got = case_now(rows)
    assert got["case"] == "pos_down" and got["line"] < got["signal"] and got["bar"] == "2029-12-31" and "2029-12-26" < got["since"] <= "2029-12-31"
    assert case_now(rows[:20]) is None and case_now([]) is None


def test_a_monthly_spell_counts_the_weekly_ones_inside_it():
    wave = [200 - i * 0.05 for i in range(1000)]                       # four years down
    rise = [150 + i * 0.25 - (18 if (i // 40) % 2 else 0) for i in range(320)]   # then up with two-month dips
    rows = days(wave + rise)
    spells = month_spells(rows, NOW)
    assert spells and spells[-1]["open"] is (month_rising(rows, NOW) is True) and spells[-1]["weeks"] >= 2
    assert month_spells(rows[:200], NOW) == [] and month_rising([], NOW) is None
