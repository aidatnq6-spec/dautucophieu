"""Cấp độ tài chính 1–8 (spec 2026-12-26, mục 2): made-up figures, 10 tr spent a month."""

from decimal import Decimal

from investment_agent.domain.financial_level import financial_level, level_change

TR = 1_000_000


def level(**over):
    base = {"income": 30, "spending": 10, "quick": 100, "net_worth": 500, "debt": 0, "financial": 150, "passive": 2, "independent": None,
            "freedom": None, "gives": False}
    base.update(over)
    gives = base.pop("gives")
    return financial_level(**{k: Decimal(v) * TR if v is not None else None for k, v in base.items()}, gives=gives, reasons={})


def state(out, n):
    return next(c for c in out["conditions"] if c["level"] == n)


def test_levels_one_and_two_follow_the_monthly_cash_flow():
    assert level(income=9, net_worth=0)["level"] == 1 and level(income=10, net_worth=-5)["level"] == 1
    assert level(quick=0)["level"] == 2
    outside = level(income=9, net_worth=500)
    assert outside["level"] is None and outside["status"] == "outside"  # the lesson has no place for it: said, not guessed


def test_six_months_of_money_at_hand_is_level_three():
    short = level(quick=45)
    assert short["level"] == 2 and state(short, 3) == {"level": 3, "state": "short", "value": "45000000", "need": "60000000", "gap": "15000000", "reason": None}
    assert short["next"] == 3
    assert level(quick=60, net_worth=0, financial=60)["level"] == 3


def test_no_debt_is_level_four_and_debt_does_not_hold_the_later_levels_back():
    assert level(financial=100)["level"] == 4  # under a year of spending
    owing = level(debt=300)
    assert owing["level"] == 5 and owing["in_debt"] is True and state(owing, 4)["state"] == "debt" and state(owing, 4)["gap"] == "300000000"
    small = level(debt=300, financial=100)
    assert small["level"] == 3 and small["next"] == 5
    assert level(debt=300, net_worth=-1)["level"] == 3 and level(debt=300, net_worth=-1)["next"] == 4


def test_level_five_counts_the_years_covered():
    out = level(financial=650)
    assert out["level"] == 5 and out["years_covered"] == "5.4" and out["milestone"] == 5
    assert level(financial=1200)["milestone"] == 10 and level(financial=119)["milestone"] is None


def test_income_from_assets_gives_six_and_seven_and_the_tick_eight():
    assert level(passive=10)["level"] == 6 and level(passive=10, independent=12)["level"] == 5
    assert level(passive=10, independent=12)["conditions"][4]["gap"] == "2000000"
    unset = level(passive=50)
    assert unset["level"] == 6 and state(unset, 7) == {"level": 7, "state": "unknown", "value": "50000000", "need": None, "gap": None, "reason": "freedom_not_set"}
    assert level(passive=50, freedom=40)["level"] == 7 and level(passive=50, freedom=40, gives=True)["level"] == 8
    assert level(gives=True)["level"] == 5  # the tick alone lifts nothing


def test_a_figure_not_known_stops_the_climb_and_says_so():
    out = financial_level(income=Decimal(30), spending=Decimal(10), quick=None, net_worth=None, debt=None, financial=None, passive=None,
                          independent=None, freedom=None, gives=False, reasons={"quick": "no_deposit_book", "property": "no_property_book", "passive": "no_tower"})
    assert out["level"] == 2 and out["next"] == 3 and state(out, 3)["state"] == "unknown" and state(out, 3)["reason"] == "no_deposit_book"
    assert state(out, 4)["reason"] == "no_property_book" and state(out, 6)["reason"] == "no_tower"
    nothing = financial_level(income=None, spending=None, quick=None, net_worth=None, debt=None, financial=None, passive=None, independent=None,
                              freedom=None, gives=False, reasons={"cashflow": "no_cashflow"})
    assert nothing["level"] is None and nothing["status"] == "unknown" and nothing["conditions"][0]["reason"] == "no_cashflow"
    below = level(income=5, net_worth=None)
    assert below["level"] is None and below["status"] == "unknown"


def test_the_change_is_against_the_last_month_stored_before_this_one():
    months = {"2026-10": {"level": 3}, "2026-11": {"level": 5}, "2026-12": {"level": 5}}
    assert level_change(months, level=5, month="2026-12") == {"month": "2026-11", "level": 5, "change": "same"}
    assert level_change(months, level=4, month="2026-11") == {"month": "2026-10", "level": 3, "change": "up"}
    assert level_change(months, level=2, month="2027-01")["change"] == "down"
    assert level_change({"2026-11": {"level": None}}, level=5, month="2026-12") is None and level_change(months, level=None, month="2027-01") is None
