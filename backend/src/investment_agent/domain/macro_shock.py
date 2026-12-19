"""Bốn cú sốc cung – cầu (MAI buổi 3, owner 19/12/2026): the lesson's AS–AD table read from the direction of GDP growth and inflation against the
period right before, by quarter (Cục Thống kê) and by year (World Bank). A change under the owner's 0.5 point on either side is "không rõ".
Only directions are seen, never causes. Descriptive, pure: no I/O, no forecast."""

from __future__ import annotations

from decimal import Decimal

BAND = Decimal("0.5")  # owner 19/12/2026
QUARTERS, YEARS = 8, 15
UNCLEAR = "không rõ"
KINDS = {  # the lesson's own table
    "cầu tích cực": {"gdp": "tăng", "cpi": "tăng", "vi_du": "Kích thích kinh tế mạnh hoặc tiêu dùng bùng nổ",
                     "phan_ung": "Thắt chặt tiền tệ và giảm chi tiêu công"},
    "cầu tiêu cực": {"gdp": "giảm", "cpi": "giảm", "vi_du": "Tiêu dùng và đầu tư cùng sụt giảm", "phan_ung": "Kích thích tài khóa và hạ lãi suất"},
    "cung tiêu cực": {"gdp": "giảm", "cpi": "tăng", "vi_du": "Giá dầu tăng vọt hoặc đứt gãy chuỗi cung ứng",
                      "phan_ung": "Khó xử: vừa kiềm chế lạm phát vừa hỗ trợ tăng trưởng"},
    "cung tích cực": {"gdp": "tăng", "cpi": "giảm", "vi_du": "Công nghệ mới làm chi phí đầu vào rẻ đi", "phan_ung": "Trạng thái phát triển lý tưởng"},
}
NOTE = ("Xếp theo hướng đổi của tăng trưởng GDP và lạm phát CPI so với kỳ liền trước, cả hai đều là mức so cùng kỳ năm trước; đổi dưới 0,5 điểm % (ngưỡng bạn "
        "đặt) thì không rõ. Bảng chỉ nhìn hướng của hai con số, không biết nguyên nhân: một kỳ có thể có cả sốc cung và sốc cầu, và giá do Nhà nước quản lý "
        "cũng làm CPI đổi. Mô tả kỳ đã qua, không dự báo.")


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f") if value else "0"


def _name(key: str) -> str:
    return f"quý {('I', 'II', 'III', 'IV')[int(key[-1]) - 1]}/{key[:4]}" if "-Q" in key else f"năm {key}"


def _before(key: str) -> str:
    if "-Q" not in key:
        return str(int(key) - 1)
    year, quarter = int(key[:4]), int(key[-1])
    return f"{year}-Q{quarter - 1}" if quarter > 1 else f"{year - 1}-Q4"


def _kind(gdp: Decimal, cpi: Decimal) -> tuple[str, str | None]:
    small = [name for name, change in (("GDP", gdp), ("CPI", cpi)) if abs(change) < BAND]
    if small:
        return UNCLEAR, f"{' và '.join(small)} đổi dưới {_plain(BAND).replace('.', ',')} điểm"
    return ("cầu tích cực" if cpi > 0 else "cung tích cực") if gdp > 0 else ("cung tiêu cực" if cpi > 0 else "cầu tiêu cực"), None


def _rows(points: dict[str, dict]) -> list[dict]:
    rows = []
    for key in sorted(points):
        now, then = points[key], points.get(_before(key), {})
        row = {"ky": key, "ten": _name(key), "gdp": now.get("gdp"), "cpi": now.get("cpi"), "doi_gdp": None, "doi_cpi": None, "loai": None}
        lacking = [label for f, label in (("gdp", "GDP"), ("cpi", "CPI")) if now.get(f) is None]
        if lacking:
            row["ly_do"] = f"Thiếu {' và '.join(lacking)} {_name(key)}"
        elif then.get("gdp") is None or then.get("cpi") is None:
            row["ly_do"] = f"Chưa có số {_name(_before(key))} để so"
        else:
            gdp, cpi = (Decimal(now[f]) - Decimal(then[f]) for f in ("gdp", "cpi"))
            row["loai"], row["ly_do"] = _kind(gdp, cpi)
            row |= {"doi_gdp": _plain(gdp), "doi_cpi": _plain(cpi)}
        rows.append(row)
    return rows


def shocks(years: list[dict], quarters: dict[str, dict[str, str]]) -> dict:
    """years: golden_rule()["nam"] (World Bank GDP and the average of twelve monthly CPI figures); hien_tai: the latest quarter compared."""
    by_quarter = _rows(quarters)
    return {"quy": by_quarter[-QUARTERS:], "nam": _rows({str(y["nam"]): {"gdp": y["gdp"], "cpi": y["cpi"]} for y in years})[-YEARS:],
            "hien_tai": next((r for r in reversed(by_quarter) if r["loai"]), None),
            "ly_do_quy": None if by_quarter else "Chưa có GDP và CPI theo quý trong kho", "cac_loai": KINDS, "nguong": _plain(BAND), "luu_y": NOTE}
