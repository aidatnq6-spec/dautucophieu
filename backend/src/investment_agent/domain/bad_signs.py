"""The four bad signs of Sáu bước trước khi mua (spec 2026-12-27-sau-buoc-design.md), apart so that Kiểm chứng quy tắc kỹ thuật counts the very same ones."""

from __future__ import annotations

from .price_room import CLOSE_BY, NARROW

SIGNS = ("week_down", "under_ma50", "near_low", "narrow")


def signs(close: float, *, average: float | None, above: dict | None, below: dict | None, week: str | None) -> dict[str, bool | None]:
    """Each of SIGNS: True, False, or None when there is too little price to say. No old level on a side means that sign is not there."""
    return {"week_down": None if week is None else week == "down", "under_ma50": None if average is None else close < average,
            "near_low": below is not None and close / below["price"] - 1 <= CLOSE_BY,
            "narrow": above is not None and below is not None and above["price"] / below["price"] - 1 < NARROW}
