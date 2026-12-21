"""Chỉ báo Dẫn dắt / Trùng / Trễ (MAI buổi 1, owner 19/12/2026): Vietnam's stored series sorted by the lesson's three groups, each with
its latest figure, the one before and the direction. An indicator the lesson names but no public source here reads automatically
(unemployment) keeps its row with the reason, never a figure from elsewhere. Pure: the series come in.
"""

from datetime import date
from decimal import Decimal, InvalidOperation

Points = list[tuple[date, str]]

MISSING = "Chưa có số trong kho"
NOTE = ("Theo bảng chỉ báo của bài MAI buổi 1: dẫn dắt đổi trước nền kinh tế, trùng đổi cùng lúc, trễ phản ánh kết quả sau khi kinh tế đã "
        "diễn ra. Hướng là so với kỳ trước của chính chuỗi (tháng, phiên hay năm), không phải đánh giá tốt hay xấu. Chỉ báo bài nêu mà "
        "chưa có nguồn công khai đọc tự động thì ghi thiếu, không lấy số ước lượng.")

# the stored series the groups read (owner, 19/12/2026 and 21/12/2026)
SERIES = ("vn_pmi", "vn_retail_yoy", "vn_credit_ytd", "vn10y", "vn_interbank_1m", "wb_vn_iip", "port_container_yoy", "vn_retail_real_ytd",
          "vn_retail_real_ytd_prior", "vn_cpi_yoy")

# (id, name, unit, note) per group; an id without a series in the store is listed with its reason
GROUPS = (
    ("dan_dat", "Chỉ báo dẫn dắt", "Đổi trước khi nền kinh tế thực sự thay đổi; dùng để dự báo xu hướng.", (
        ("vn_pmi", "PMI sản xuất (S&P Global)", "điểm", "Trên 50 là mở rộng."),
        ("vn_retail_yoy", "Tổng mức bán lẻ hàng hóa và dịch vụ, so cùng kỳ", "%", "Danh nghĩa, chưa trừ lạm phát."),
        ("chenh_lech_ngan_dai", "Chênh lệch lợi suất TPCP 10 năm − lãi suất liên ngân hàng 1 tháng", "điểm %",
         "Âm là lãi suất ngắn hạn cao hơn dài hạn (đường lãi suất đảo ngược)."),
        ("vn_credit_ytd", "Tăng trưởng tín dụng so với cuối năm trước (NHNN)", "%",
         "Số lũy kế tự tăng dần trong năm, nên kỳ trước và hướng là so với cùng tháng năm trước."),
    )),
    ("trung", "Chỉ báo trùng", "Đổi cùng lúc với chu kỳ kinh tế thực tế.", (
        ("wb_vn_iip", "Sản xuất công nghiệp (World Bank, giá cố định 2010, đã điều chỉnh mùa vụ)", "USD",
         "Đại diện chỉ số sản xuất công nghiệp IIP; World Bank công bố chậm vài tháng."),
        ("port_container_yoy", "Container qua cảng, so cùng kỳ", "%", "Đại diện khối lượng vận tải hàng hóa."),
        ("vn_retail_real_ytd", "Bán lẻ hàng hóa và dịch vụ lũy kế từ đầu năm, đã trừ giá, so cùng kỳ (Cục Thống kê)", "%",
         "Cục Thống kê chỉ công bố số đã trừ giá lũy kế từ đầu năm; kỳ trước là lũy kế đến tháng trước."),
    )),
    ("tre", "Chỉ báo trễ", "Phản ánh kết quả sau khi hoạt động kinh tế đã diễn ra.", (
        ("gdp", "Tăng trưởng GDP thực (World Bank, theo năm)", "%", "Số theo năm; GDP từng quý ở khối Bốn cú sốc cung – cầu."),
        ("vn_cpi_yoy", "Lạm phát CPI so cùng kỳ (Cục Thống kê)", "%", None),
        ("that_nghiep", "Tỷ lệ thất nghiệp", "%", None),
    )),
)
NO_SOURCE = {
    "that_nghiep": "Chưa có nguồn đọc tự động: Cục Thống kê công bố theo quý trong báo cáo lao động việc làm",
}


def _d(v) -> Decimal | None:
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError, TypeError):
        return None


def _plain(d: Decimal) -> str:
    s = format(d.normalize(), "f")
    return "0" if s in ("-0", "0") else s


def _direction(now: str | None, before: str | None) -> str | None:
    a, b = _d(now), _d(before)
    if a is None or b is None:
        return None
    return "tang" if a > b else "giam" if a < b else "ngang"


def _row(ma: str, ten: str, don_vi: str, ghi_chu: str | None, latest: tuple[str, str] | None, before: str | None, reason: str | None) -> dict:
    return {"ma": ma, "ten": ten, "don_vi": don_vi, "gia_tri": latest[1] if latest else None, "ngay": latest[0] if latest else None,
            "truoc": before, "huong": _direction(latest[1], before) if latest else None, "ghi_chu": ghi_chu,
            "ly_do": None if latest else reason}


def _spread(long: Points, short: Points) -> tuple[tuple[str, str] | None, str | None]:
    s = dict(short)
    both = [(d, _d(v) - _d(s[d])) for d, v in long if d in s and _d(v) is not None and _d(s[d]) is not None]
    if not both:
        return None, None
    latest = (both[-1][0].isoformat(), _plain(both[-1][1]))
    return latest, _plain(both[-2][1]) if len(both) > 1 else None


def indicator_groups(series: dict[str, Points], gdp_years: list[dict]) -> dict:
    groups = []
    for ma, ten, y_nghia, items in GROUPS:
        rows = []
        for key, name, unit, note in items:
            if key in NO_SOURCE:
                rows.append(_row(key, name, unit, note, None, None, NO_SOURCE[key]))
            elif key == "chenh_lech_ngan_dai":
                latest, before = _spread(series.get("vn10y") or [], series.get("vn_interbank_1m") or [])
                rows.append(_row(key, name, unit, note, latest, before,
                                 "Chưa có ngày nào có cả lợi suất TPCP 10 năm và lãi suất liên ngân hàng 1 tháng"))
            elif key == "vn_credit_ytd":  # builds up through the year: only the same month a year before compares
                pts = series.get(key) or []
                last = pts[-1] if pts else None
                before = next((v for d, v in pts if (d.year, d.month) == (last[0].year - 1, last[0].month)), None) if last else None
                rows.append(_row(key, name, unit, note, (last[0].isoformat(), last[1]) if last else None, before, MISSING))
            elif key == "gdp":
                years = [y for y in gdp_years if _d(y.get("value")) is not None]
                fmt = lambda y: _plain(_d(y["value"]).quantize(Decimal("0.01")))  # noqa: E731
                latest = (str(years[-1]["year"]), fmt(years[-1])) if years else None
                rows.append(_row(key, name, unit, note, latest, fmt(years[-2]) if len(years) > 1 else None, MISSING))
            else:
                pts = series.get(key) or []
                latest = (pts[-1][0].isoformat(), pts[-1][1]) if pts else None
                if key == "vn_retail_real_ytd" and latest:  # the same period a year before, as the report gives it beside the figure
                    prior = dict(series.get("vn_retail_real_ytd_prior") or []).get(pts[-1][0])
                    note = f"{note} Cùng kỳ năm trước {prior.replace('.', ',')}% (theo báo cáo)." if prior else note
                rows.append(_row(key, name, unit, note, latest, pts[-2][1] if len(pts) > 1 else None, MISSING))
        groups.append({"ma": ma, "ten": ten, "y_nghia": y_nghia, "chi_bao": rows})
    return {"nhom": groups, "luu_y": NOTE}
