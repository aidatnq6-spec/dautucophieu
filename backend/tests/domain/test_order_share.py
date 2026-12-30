"""How many of VN100 stand in the order of a fall or of a rise (Độ rộng thị trường, spec 2026-12-27-do-rong-thi-truong-design.md)."""

from datetime import date, timedelta

import pytest

from investment_agent.domain.order_share import order_share

DAYS = [(date(2015, 9, 1) + timedelta(days=i)).isoformat() for i in range(700)]
UP, DOWN = [100 + 0.5 * i for i in range(700)], [500 - 0.5 * i for i in range(700)]
INDEX = list(zip(DAYS, [1000.0 + i for i in range(700)]))
of = lambda closes, days=DAYS: dict(zip(days, closes))  # noqa: E731


def test_the_newest_session_counts_each_order_and_a_ticker_without_a_price_is_left_out():
    out = order_share(INDEX, {"A": of(DOWN), "B": of(DOWN), "C": of(UP), "D": of([50.0] * 700), "OLD": of(UP[:300], DAYS[:300])}, least=3)
    assert (out["down"], out["up"], out["counted"]) == (2, 1, 4) and out["share"] == 0.5
    assert out["since"] == next(d for d in DAYS if d >= "2016-01-01")
    assert out["line"][-1] == {"date": DAYS[-1], "share": 0.5} and len(out["line"]) == 250


def test_too_few_tickers_tell_nothing():
    assert order_share(INDEX, {"A": of(DOWN), "B": of(DOWN)}, least=3) is None and order_share([], {}, least=0) is None


def test_the_share_is_set_among_every_session_and_a_spell_over_the_mark_is_told_once():
    # three of four fall together twice, some two hundred sessions apart; the fourth always rises
    wave = [100 - 0.4 * (i % 200) if i % 200 < 60 else 76 + 0.17 * (i % 200 - 60) for i in range(700)]
    out = order_share(INDEX, {"A": of(wave), "B": of(wave), "C": of(wave), "D": of(UP)}, least=3)
    assert 0 < out["higher"] < 1 or out["higher"] == 0
    assert out["high"] == 0.75 and out["marks"] == sorted(out["marks"]) and 2 <= len(out["marks"]) <= 4
    gaps = [(date.fromisoformat(b) - date.fromisoformat(a)).days for a, b in zip(out["marks"], out["marks"][1:])]
    assert min(gaps) > 20
    done = [d for d in out["marks"] if DAYS.index(d) + 60 < 700]
    assert out["past"]["counted"] == out["past"]["up"] == len(done)   # the index only rises here
    i = DAYS.index(done[0])
    assert out["usual"]["counted"] > len(done) and (1060.0 + i) / (1000 + i) - 1 == pytest.approx(out["past"]["median"], abs=0.02)
