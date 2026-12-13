"""Sổ ESOP nhập tay (owner, 13/12/2026; Behind the Numbers buổi 2): ESOP shares sold below the market are pay that VAS leaves out of the
income statement; the book works the cost out from the owner's entries and sets it against the year's profit. Made-up figures."""
from decimal import Decimal

import pytest

from investment_agent.domain.esop import EsopError, validate_entries, yearly

BN = 10**9


def entry(**kw):
    return {"year": "2024", "date": "2024-06-03", "shares": "25000000", "price": "10000", "market_price": "110000",
            "market_source": "VNDirect", "source": "Nghị quyết HĐQT 06/2024", **kw}


def test_the_lesson_example_costs_2500_billion_against_4800_billion_of_profit():
    rows = yearly(validate_entries([entry()]), {"2024": Decimal(4800 * BN)})
    assert rows == [{"year": "2024", "shares": "25000000", "cost": str(2500 * BN), "profit": str(4800 * BN), "after": str(2300 * BN),
                     "share": "0.5208", "missing": None}]


def test_entries_of_one_year_add_up_and_a_missing_profit_or_market_price_is_named_not_guessed():
    rows = yearly(validate_entries([entry(shares="1000000"), entry(date="2024-09-02", shares="500000", market_price="30000"),
                                    entry(year="2023", market_price=None, market_source=None)]), {"2024": Decimal(100 * BN)})
    assert [r["year"] for r in rows] == ["2023", "2024"]
    assert rows[1]["cost"] == str(100_000_000_000 + 10_000_000_000) and rows[1]["share"] == "1.1000" and rows[1]["after"] == str(-10 * BN)
    assert rows[0] == {"year": "2023", "shares": "25000000", "cost": None, "profit": None, "after": None, "share": None,
                       "missing": "Chưa có thị giá ngày 2024-06-03"}
    no_profit = yearly(validate_entries([entry()]), {})[0]
    assert no_profit["cost"] == str(2500 * BN) and no_profit["share"] is None and no_profit["missing"] == "Chưa có LNST năm 2024 trong kho"


@pytest.mark.parametrize("bad, code", [({"source": " "}, "invalid_source"), ({"year": "24"}, "invalid_year"), ({"date": "03/06/2024"}, "invalid_date"),
                                       ({"shares": "0"}, "invalid_shares"), ({"shares": "1.5"}, "invalid_shares"), ({"price": "-1"}, "invalid_price"),
                                       ({"market_price": "abc"}, "invalid_price")])
def test_bad_entries_are_refused_with_a_reason(bad, code):
    with pytest.raises(EsopError) as exc:
        validate_entries([entry(**bad)])
    assert exc.value.code == code
