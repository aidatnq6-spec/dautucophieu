"""Nhịp giảm từ đỉnh (spec 2026-12-28-nhip-giam-tu-dinh-design.md)."""

from datetime import date, timedelta

from investment_agent.domain.top_depth import SPAN, group_of, top_now, tops


def rows(closes, start=date(2022, 1, 3)):
    return [((start + timedelta(days=i)).isoformat(), float(v)) for i, v in enumerate(closes)]


RISE = [100 + i / 5 for i in range(600)]   # some twenty months without a fall of 10%, up to 219.8


def test_the_groups_are_cut_on_the_whole_number():
    assert [group_of(v) for v in (59, 60, 69, 70, 79, 80)] == ["under60", "60", "60", "70", "70", "80"]


def test_a_high_is_told_from_the_first_close_10_percent_under_it_with_the_deepest_close_since():
    kept = rows([*RISE, 210, 195, 190, 170, 180])
    assert top_now(kept[:601]) is None
    top = top_now(kept)
    assert (top["price"], top["on"], top["known_on"], top["known_price"], top["low"], top["low_on"], top["ago"]) == (RISE[-1], kept[599][0], kept[601][0], 195, 170, kept[603][0], 3)
    assert top["fell"] == round(170 / 195 - 1, 4) and (top["rsi"], top["group"]) == (100, "80")


def test_the_high_is_gone_once_passed_or_after_250_sessions():
    assert top_now(rows([*RISE, 195, 215, 219])) is not None
    assert top_now(rows([*RISE, 195, 215, 221])) is None
    assert top_now(rows([*RISE, *[195] * (SPAN + 1)])) is not None
    assert top_now(rows([*RISE, *[195] * (SPAN + 2)])) is None


def test_the_monthly_rsi_reads_no_month_that_ends_after_the_high():
    kept = rows([*RISE, 195])
    high = RISE.index(max(RISE))
    (told,) = [t for t in tops([d for d, _ in kept], [c for _, c in kept]) if t["at"] == high]
    later = [*kept, *rows([100] * 90, date.fromisoformat(kept[-1][0]) + timedelta(days=1))]
    assert next(t for t in tops([d for d, _ in later], [c for _, c in later]) if t["at"] == high)["rsi"] == told["rsi"]


def test_without_15_finished_months_nothing_is_guessed():
    assert top_now(rows([*RISE[:300], 100])) is None and top_now([]) is None
