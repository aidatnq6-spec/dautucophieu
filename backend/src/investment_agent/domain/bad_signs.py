"""The four bad signs of Sáu bước trước khi mua (spec 2026-12-27-sau-buoc-design.md), apart so that Kiểm chứng quy tắc kỹ thuật counts the very same ones."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from .moving_averages import sma, week_states
from .price_room import CLOSE_BY, NARROW, levels_around

SIGNS = ("week_down", "under_ma50", "near_low", "narrow")
SIGN_VI = {"week_down": "tuần xác nhận giảm", "under_ma50": "giá dưới MA50", "near_low": "giá trong 3% trên đáy cũ", "narrow": "dư địa giá dưới 15%"}
MANY = 3   # of the four: the measured rule "signs_three"


def signs(close: float, *, average: float | None, above: dict | None, below: dict | None, week: str | None) -> dict[str, bool | None]:
    """Each of SIGNS: True, False, or None when there is too little price to say. No old level on a side means that sign is not there."""
    return {"week_down": None if week is None else week == "down", "under_ma50": None if average is None else close < average,
            "near_low": below is not None and close / below["price"] - 1 <= CLOSE_BY,
            "narrow": above is not None and below is not None and above["price"] / below["price"] - 1 < NARROW}


def many(found: dict[str, bool | None]) -> bool | None:
    """MANY signs or more; None while one of them cannot be told."""
    return None if None in found.values() else sum(found.values()) >= MANY


def signs_through(close: list[float], done: list[tuple], pivots: list[dict], sessions: Iterable[int]) -> Iterator[tuple[int, int, dict | None, dict]]:
    """(session, finished weeks by then, nearest high over the close, its signs) for each of the rising `sessions`, knowing only what was known
    on it. done: weeks() of the closes; pivots: swings() of them."""
    states, average = week_states([c for *_, c in done]), sma(close, 50)
    k, known = 0, 0
    for i in sessions:
        while k < len(done) and done[k][0] <= i:
            k += 1
        while known < len(pivots) and pivots[known]["known"] <= i:
            known += 1
        above, below = levels_around(pivots[:known], close[i])
        yield i, k, above, signs(close[i], average=average[i], above=above, below=below, week=states[k - 1] if k else None)
