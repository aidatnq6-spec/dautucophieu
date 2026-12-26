from datetime import date
from decimal import Decimal as D

import pytest
from pydantic import ValidationError

from investment_agent.domain.forecast_book import Forecast, scoreboard, settle

MADE, DUE = date(2027, 1, 1), date(2027, 12, 31)
BASE = {"who": "Podcast", "text": "Dự báo", "metric": "VNINDEX", "made_on": MADE, "due": DUE}


def f(**over):
    return Forecast(**{**BASE, **over})


def pts(*rows):
    return [(date.fromisoformat(d), D(v)) for d, v in rows]


def said(forecast, *rows):
    return settle(forecast, pts(*rows))


def test_only_fields_of_its_own_kind_are_taken():
    window = {"window_from": date(2027, 1, 1), "window_to": date(2027, 6, 30)}
    for bad in ({"kind": "at"}, {"kind": "at", "low": "5", "high": "4"}, {"kind": "touch", "level": "5"}, {"kind": "bottom", "window_from": date(2027, 1, 1)},
                {"kind": "bottom", **window, "level": "5", "direction": "up"}, {"kind": "at", "low": "5", "due": MADE}, {"kind": "at", "low": "5", "metric": "S:fpt"},
                {"kind": "at", "low": "5", "who": "  "}, {"kind": "top", "window_from": date(2027, 1, 1), "window_to": date(2028, 1, 1)}, {"kind": "at", "low": "NaN"}):
        with pytest.raises(ValidationError):
            f(**bad)
    assert f(kind="bottom", **window).kind == "bottom"


def test_the_figure_on_the_due_day_is_settled_once_a_later_one_is_stored():
    fed = f(kind="at", low="4.5", high="5")
    assert said(fed, ("2027-06-30", "4.6")) | {} == {"status": "waiting", "leaning": True, "reason": None, "decided_by": {"date": "2027-06-30", "value": "4.6"}, "latest": {"date": "2027-06-30", "value": "4.6"}}
    assert said(fed, ("2027-12-31", "5.1"))["status"] == "waiting"
    out = said(fed, ("2027-12-30", "5.1"), ("2028-01-03", "4.6"))
    assert out["status"] == "wrong" and out["decided_by"]["value"] == "5.1"
    assert said(fed, ("2027-12-30", "5"), ("2028-01-03", "9"))["status"] == "right"
    assert said(fed, ("2027-10-01", "4.6"), ("2028-01-03", "4.6"))["reason"] == "gap_at_due"
    assert said(fed)["reason"] == "no_figures"


def test_a_level_reached_settles_at_once():
    up = f(kind="touch", level="2000", direction="up")
    assert said(up, ("2026-12-31", "2100"), ("2027-01-04", "1900"))["status"] == "waiting"  # reached before it was said does not count
    out = said(up, ("2027-01-04", "1900"), ("2027-03-01", "2001"), ("2027-04-01", "1500"))
    assert out["status"] == "right" and out["decided_by"]["date"] == "2027-03-01"
    assert said(up, ("2027-01-04", "1900"), ("2028-01-03", "2500"))["status"] == "wrong"
    assert said(up, ("2027-08-01", "1900"), ("2028-01-03", "2500"))["reason"] == "late_start"
    assert said(f(kind="touch", level="1400", direction="down"), ("2027-01-04", "1400"))["status"] == "right"


def test_the_bottom_must_fall_in_the_window():
    low = f(kind="bottom", window_from=date(2027, 1, 1), window_to=date(2027, 6, 30))
    start = ("2027-01-04", "1500")
    assert said(low, start, ("2027-04-01", "1300"), ("2027-09-01", "1400"))["status"] == "waiting"
    assert said(low, start, ("2027-04-01", "1300"), ("2027-09-01", "1400"))["leaning"] is True
    out = said(low, start, ("2027-04-01", "1300"), ("2027-09-01", "1200"))
    assert out["status"] == "wrong" and out["decided_by"] == {"date": "2027-09-01", "value": "1200"}  # early: the window can no longer hold it
    assert said(low, start, ("2027-04-01", "1300"), ("2028-01-03", "900"))["status"] == "right"
    assert said(low, ("2027-05-01", "1300"))["reason"] == "late_start"


def test_a_peak_held_flat_counts_if_any_of_its_days_is_in_the_window():
    top = f(kind="top", window_from=date(2027, 4, 1), window_to=date(2027, 6, 30))
    flat = [("2027-01-04", "6"), ("2027-03-20", "7"), ("2027-04-10", "7")]
    assert said(top, *flat, ("2028-01-03", "5"))["status"] == "right"
    assert said(top, ("2027-01-04", "6"))["leaning"] is None  # the window has not begun


def test_each_persons_count():
    assert scoreboard([("A", "waiting"), ("B", "right"), ("B", "wrong"), ("A", "right")]) == [
        {"who": "B", "right": 1, "wrong": 1, "waiting": 0, "unknown": 0}, {"who": "A", "right": 1, "wrong": 0, "waiting": 1, "unknown": 0}]
