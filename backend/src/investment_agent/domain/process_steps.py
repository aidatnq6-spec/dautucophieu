"""Bảng 8 bước (spec 2026-12-26 quy trình danh mục): when each of the lesson's eight steps was last done, read from what the owner saved or marked, and which are
overdue by the step's own months."""

from datetime import date
from typing import Annotated

from pydantic import Field, model_validator

from .models import ContractModel
from .thesis import _add_months

STEPS = {"goal": ("Xác định mục tiêu", "/profile"), "macro": ("Dựng kịch bản vĩ mô", "/macro"), "assets": ("Phân bổ các lớp tài sản", "/profile?tab=ke-hoach"),
         "structure": ("Cấu trúc danh mục cổ phiếu", "/portfolio#co-cau"), "orders": ("Chọn mã và cách vào lệnh", "/journal"), "execute": ("Thực thi và nắm giữ", "/portfolio#giao-dich"),
         "evaluate": ("Đánh giá hiệu quả", "/year"), "rebalance": ("Quản trị rủi ro, tái cấu trúc", "/profile?tab=ke-hoach")}
NO_DUE = {"execute"}  # not trading is not being late
DEFAULT_MONTHS = 6  # the rhythm Rà soát 6 tháng already has


class StepTerms(ContractModel):
    months: dict[str, Annotated[int, Field(strict=True, ge=1, le=36)]] = Field(default_factory=dict)
    marks: dict[str, date] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _known(self):
        if set(self.months) - (set(STEPS) - NO_DUE) or set(self.marks) - set(STEPS):
            raise ValueError("unknown step")
        return self


def process_steps(terms: StepTerms, done: dict[str, list[tuple[str, date]]], *, today: date) -> list[dict]:
    """done: step → (what was saved, its day). The latest day counts, a mark included."""
    out = []
    for step, (name, href) in STEPS.items():
        seen = [*done.get(step, []), *([("bạn đánh dấu", terms.marks[step])] if step in terms.marks else [])]
        what, last = max(seen, key=lambda x: x[1]) if seen else (None, None)
        months = None if step in NO_DUE else terms.months.get(step, DEFAULT_MONTHS)
        due = _add_months(last, months) if last and months else None
        out.append({"id": step, "name": name, "href": href, "what": what, "last": last.isoformat() if last else None, "months": months,
                    "due": due.isoformat() if due else None, "status": "never" if last is None else "overdue" if due and today > due else "ok"})
    return out
