"""So với quy ước chuẩn (bài Các phương pháp phân tích BCTC, owner 22/12/2026): the "An toàn tối thiểu" set of conventional safety
thresholds the owner chose for a general company's liquidity and debt ratios. Only a mark on the ratio tables, not a sign of
Chất lượng báo cáo; banks, securities firms and insurers keep their own ratios and have none.

The quick ratio is the app's own, (current assets − inventory) ÷ current liabilities from the statements store: VNDirect's
QUICK_RATIO_AQ came out below nought for 32 of 42 watched tickers on 22/12/2026 and is not used. The cash ratio (bài Bộ chỉ số
thanh khoản, owner 22/12/2026) is the app's own too, (tiền + tương đương tiền) ÷ nợ ngắn hạn, with no threshold: the lesson's 1 lần
was met by 1 to 3 of 42 watched tickers, so the owner chose to show the figure only."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

QUICK = "APP_QUICK_RATIO"
QUICK_LABEL = "Thanh toán nhanh ((tài sản ngắn hạn − hàng tồn kho) ÷ nợ ngắn hạn, ứng dụng tính)"
CASH = "APP_CASH_RATIO"
CASH_LABEL = "Thanh toán bằng tiền ((tiền + tương đương tiền) ÷ nợ ngắn hạn, ứng dụng tính)"
# Bài Chỉ số thanh khoản HPG (owner, 22/12/2026): the lesson's acid test adds short-term investments (bank deposits); no threshold
IMMEDIATE = "APP_IMMEDIATE_RATIO"
IMMEDIATE_LABEL = "Thanh toán tức thời ((tiền + đầu tư tài chính ngắn hạn) ÷ nợ ngắn hạn, ứng dụng tính)"
# code: (direction, threshold, the rule in words); "min" breaches below the threshold, "max" above it
BENCHMARKS = {
    "CURRENT_RATIO_AQ": ("min", Decimal(1), "thanh toán hiện thời từ 1 lần"),
    QUICK: ("min", Decimal("0.5"), "thanh toán nhanh từ 0,5 lần"),
    "DEBT_TO_EQUITY_AQ": ("max", Decimal(1), "nợ vay ÷ vốn chủ từ 1 lần trở xuống"),
    "INTEREST_COVERAGE_TR": ("min", Decimal("1.5"), "khả năng trả lãi vay 4 quý từ 1,5 lần"),
    "DEBT_EBITDA": ("max", Decimal(4), "nợ vay ÷ EBITDA 4 quý từ 4 lần trở xuống (EBITDA âm là vượt)"),
}
# Bài Bộ chỉ số thanh khoản (owner, 22/12/2026): a current ratio over 4 lần is money idle in current assets; its own mark, apart
# from the safety floor above, and never a breach of it
IDLE = {"CURRENT_RATIO_AQ": (Decimal(4), "trên 4 lần: vốn ngắn hạn có thể đang đọng (tiền, phải thu, tồn kho nhiều so với nợ ngắn hạn)")}
NOTE = ("Quy ước an toàn tối thiểu (chủ sở hữu chọn, 22/12/2026): thanh toán hiện thời từ 1 lần, thanh toán nhanh từ 0,5 lần, nợ vay ÷ vốn chủ "
        "từ 1 lần trở xuống, khả năng trả lãi vay từ 1,5 lần, nợ vay ÷ EBITDA từ 4 lần trở xuống. Ngưỡng quy ước chung, không tính theo ngành: "
        "đọc cùng trung vị ngành; ô vượt ngưỡng chỉ là điểm cần xem, không phải kết luận. Thanh toán hiện thời trên 4 lần được đánh dấu đọng vốn "
        "riêng (bài Bộ chỉ số thanh khoản), không tính là vượt ngưỡng an toàn.")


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


def idle(code: str, value) -> bool | None:
    """Whether a ratio is over its idle-money mark; None for a ratio without one or without a value."""
    rule, v = IDLE.get(code), _num(value) if value is not None else None
    return None if rule is None or v is None else v > rule[0]


def mark(code: str, value) -> dict | None:
    """The rule in words and whether the value breaks it (vuot None without a value), with the idle-money mark where there is one;
    None for a ratio without a threshold."""
    rule = BENCHMARKS.get(code)
    if rule is None:
        return None
    upper = {"dong_von": idle(code, value), "nguong_tren": IDLE[code][1]} if code in IDLE else {}
    return {"nguong": rule[2], "vuot": breach(code, value), **upper}


def rule_of(code: str) -> dict | None:
    """The threshold as the web reads it: side ("min"/"max"), value and words, and the idle-money mark (upper) where there is one."""
    rule = BENCHMARKS.get(code)
    if rule is None:
        return None
    upper = {"upper": str(IDLE[code][0]), "upper_text": IDLE[code][1]} if code in IDLE else {}
    return {"side": rule[0], "value": str(rule[1]), "text": rule[2], **upper}


def _quarter_end(period: str) -> str:
    year, q = period[:4], int(period[-1])
    return f"{year}-{('03-31', '06-30', '09-30', '12-31')[q - 1]}"


def _by_quarter(quarters: dict[str, dict], keys: tuple[str, ...], value) -> dict[str, str | None]:
    out = {}
    for period, f in quarters.items():
        nums = [_num(f.get(k)) if f.get(k) is not None else None for k in keys]
        out[_quarter_end(period)] = (None if None in nums or nums[-1] <= 0
                                     else str(value(*nums).quantize(Decimal("0.01"), ROUND_HALF_UP)))
    return out


def quick_ratios(quarters: dict[str, dict]) -> dict[str, str | None]:
    """The quick ratio of each stored quarter, keyed by its quarter end (the ratio store's keys); None without a line or a positive
    current liabilities."""
    return _by_quarter(quarters, ("current_assets", "inventory", "current_liabilities"), lambda ca, inv, cl: (ca - inv) / cl)


def cash_ratios(quarters: dict[str, dict]) -> dict[str, str | None]:
    """The cash ratio of each stored quarter, as quick_ratios."""
    return _by_quarter(quarters, ("cash", "current_liabilities"), lambda cash, cl: cash / cl)


def immediate_ratios(quarters: dict[str, dict]) -> dict[str, str | None]:
    """The immediate ratio of each stored quarter, as quick_ratios; blank without the short-term investments line."""
    return _by_quarter(quarters, ("cash", "st_investments", "current_liabilities"), lambda cash, sti, cl: (cash + sti) / cl)


def app_ratios(quarters: dict[str, dict]) -> dict[str, tuple[str, dict[str, str | None]]]:
    """The app's own liquidity ratios in the table's order: code to (label, value by quarter end)."""
    return {QUICK: (QUICK_LABEL, quick_ratios(quarters)), CASH: (CASH_LABEL, cash_ratios(quarters)),
            IMMEDIATE: (IMMEDIATE_LABEL, immediate_ratios(quarters))}
