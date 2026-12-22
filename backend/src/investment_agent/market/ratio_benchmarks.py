"""So với quy ước chuẩn (bài Các phương pháp phân tích BCTC, owner 22/12/2026): the "An toàn tối thiểu" set of conventional safety
thresholds the owner chose for a general company's liquidity and debt ratios. Only a mark on the ratio tables, not a sign of
Chất lượng báo cáo; banks, securities firms and insurers keep their own ratios and have none.

The quick ratio is the app's own, (current assets − inventory) ÷ current liabilities from the statements store: VNDirect's
QUICK_RATIO_AQ came out below nought for 32 of 42 watched tickers on 22/12/2026 and is not used."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

QUICK = "APP_QUICK_RATIO"
QUICK_LABEL = "Thanh toán nhanh ((tài sản ngắn hạn − hàng tồn kho) ÷ nợ ngắn hạn, ứng dụng tính)"
# code: (direction, threshold, the rule in words); "min" breaches below the threshold, "max" above it
BENCHMARKS = {
    "CURRENT_RATIO_AQ": ("min", Decimal(1), "thanh toán hiện thời từ 1 lần"),
    QUICK: ("min", Decimal("0.5"), "thanh toán nhanh từ 0,5 lần"),
    "DEBT_TO_EQUITY_AQ": ("max", Decimal(1), "nợ vay ÷ vốn chủ từ 1 lần trở xuống"),
    "INTEREST_COVERAGE_TR": ("min", Decimal("1.5"), "khả năng trả lãi vay 4 quý từ 1,5 lần"),
    "DEBT_EBITDA": ("max", Decimal(4), "nợ vay ÷ EBITDA 4 quý từ 4 lần trở xuống (EBITDA âm là vượt)"),
}
NOTE = ("Quy ước an toàn tối thiểu (chủ sở hữu chọn, 22/12/2026): thanh toán hiện thời từ 1 lần, thanh toán nhanh từ 0,5 lần, nợ vay ÷ vốn chủ "
        "từ 1 lần trở xuống, khả năng trả lãi vay từ 1,5 lần, nợ vay ÷ EBITDA từ 4 lần trở xuống. Ngưỡng quy ước chung, không tính theo ngành: "
        "đọc cùng trung vị ngành; ô vượt ngưỡng chỉ là điểm cần xem, không phải kết luận.")


def _num(v) -> Decimal | None:
    try:
        d = Decimal(str(v))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return d if d.is_finite() else None


def breach(code: str, value) -> bool | None:
    """Whether a ratio is past its threshold; None for a ratio without one or without a value."""
    rule, v = BENCHMARKS.get(code), _num(value) if value is not None else None
    if rule is None or v is None:
        return None
    side, threshold, _ = rule
    if code == "DEBT_EBITDA" and v < 0:
        return True
    return v < threshold if side == "min" else v > threshold


def mark(code: str, value) -> dict | None:
    """The rule in words and whether the value breaks it (vuot None without a value); None for a ratio without a threshold."""
    rule = BENCHMARKS.get(code)
    return None if rule is None else {"nguong": rule[2], "vuot": breach(code, value)}


def rule_of(code: str) -> dict | None:
    """The threshold as the web reads it: side ("min"/"max"), value and words."""
    rule = BENCHMARKS.get(code)
    return None if rule is None else {"side": rule[0], "value": str(rule[1]), "text": rule[2]}


def _quarter_end(period: str) -> str:
    year, q = period[:4], int(period[-1])
    return f"{year}-{('03-31', '06-30', '09-30', '12-31')[q - 1]}"


def quick_ratios(quarters: dict[str, dict]) -> dict[str, str | None]:
    """The quick ratio of each stored quarter, keyed by its quarter end (the ratio store's keys); None without a line or a positive
    current liabilities."""
    out = {}
    for period, f in quarters.items():
        ca, inv, cl = (_num(f.get(k)) if f.get(k) is not None else None for k in ("current_assets", "inventory", "current_liabilities"))
        out[_quarter_end(period)] = (None if None in (ca, inv, cl) or cl <= 0
                                     else str(((ca - inv) / cl).quantize(Decimal("0.01"), ROUND_HALF_UP)))
    return out
