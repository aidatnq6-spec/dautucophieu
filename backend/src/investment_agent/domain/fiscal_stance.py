"""Tài khóa và phối hợp chính sách (MAI buổi 3, owner 19/12/2026). The fiscal label follows the owner's rule on figures since January against
the year before: loose when total spending and budget investment are both up 10% or more, tight when both fall, neutral between. It is then set
beside the monetary label (domain/monetary_transmission.py). Descriptive, pure: no I/O, no recommendation."""

from __future__ import annotations

from decimal import Decimal

LOOSE_FROM = Decimal("10")  # owner 19/12/2026, % against the year before, on both figures
ROWS = 12
NOTE = ("Số lũy kế từ đầu năm trong báo cáo hằng tháng của Cục Thống kê, là số ước và có thể được sửa. Nhãn theo ngưỡng bạn đặt: mở rộng khi tổng chi ngân "
        "sách và vốn đầu tư từ ngân sách cùng tăng từ 10% so cùng kỳ, thắt chặt khi cả hai cùng giảm, còn lại trung tính. Mức tăng chưa trừ lạm phát.")
NOTE_MIX = ("Theo bài MAI buổi 3, kết hợp thuận lợi nhất cho chứng khoán là tiền tệ nới lỏng vừa phải và tài khóa mở rộng. Nhãn tiền tệ theo lãi suất liên "
            "ngân hàng 1 tháng trong 20 phiên nên đổi nhanh hơn nhãn tài khóa theo tháng. Chỉ mô tả, không khuyến nghị.")
MIX = {
    ("nới lỏng", "mở rộng"): "Lãi suất hạ và ngân sách chi mạnh cùng đẩy tổng cầu",
    ("nới lỏng", "trung tính"): "Tổng cầu dựa nhiều vào tiền tệ; tài khóa chưa góp thêm rõ rệt",
    ("nới lỏng", "thắt chặt"): "Dựa hẳn vào tiền tệ khi ngân sách chi ít đi; bài lưu ý kiểu này dễ tạo áp lực lên tỷ giá và lạm phát",
    ("trung tính", "mở rộng"): "Chi ngân sách và đầu tư công là lực đẩy chính; lãi suất không hỗ trợ thêm",
    ("trung tính", "trung tính"): "Chưa chính sách nào đẩy hay kìm tổng cầu rõ rệt",
    ("trung tính", "thắt chặt"): "Ngân sách chi ít đi làm giảm tổng cầu; lãi suất không bù lại",
    ("thắt chặt", "mở rộng"): "Ngân sách và đầu tư công đẩy tổng cầu trong khi lãi suất liên ngân hàng tăng, hai chính sách kéo ngược chiều",
    ("thắt chặt", "trung tính"): "Lãi suất tăng kìm tổng cầu; ngân sách không bù lại",
    ("thắt chặt", "thắt chặt"): "Lãi suất tăng và ngân sách chi ít đi cùng kìm tổng cầu",
}


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f") if value else "0"


def _label(row: dict) -> str | None:
    if "chi_cung_ky" not in row or "dau_tu_cung_ky" not in row:
        return None
    both = [Decimal(row["chi_cung_ky"]), Decimal(row["dau_tu_cung_ky"])]
    return "mở rộng" if min(both) >= LOOSE_FROM else "thắt chặt" if max(both) < 0 else "trung tính"


def fiscal_view(months: dict[str, dict[str, str]]) -> dict:
    """The latest month, the label of the latest month with both figures, disbursement against the year before, and the last twelve months."""
    if not months:
        return {"ly_do": "Chưa có số thu chi ngân sách trong kho"}
    rows = [{"thang": m, **months[m], "nhan": _label(months[m])} for m in sorted(months)]
    last = rows[-1]
    labelled = next((r for r in reversed(rows) if r["nhan"]), None)
    paid = next((r for r in reversed(rows) if "dau_tu_ke_hoach" in r and "dau_tu_ke_hoach_nam_truoc" in r), None)
    return {"thang": last["thang"], "moi_nhat": last, "nhan": labelled["nhan"] if labelled else None,
            "can_doi": _plain(Decimal(last["thu"]) - Decimal(last["chi"])) if "thu" in last and "chi" in last else None,
            "thang_nhan": labelled["thang"] if labelled else None,
            "can_cu_nhan": {k: labelled[k] for k in ("chi_cung_ky", "dau_tu_cung_ky")} if labelled else None,
            "ly_do_nhan": None if labelled else "Chưa có tháng nào có cả mức tăng tổng chi và vốn đầu tư từ ngân sách",
            "giai_ngan": {"thang": paid["thang"], "ke_hoach": paid["dau_tu_ke_hoach"], "nam_truoc": paid["dau_tu_ke_hoach_nam_truoc"],
                          "chenh": _plain(Decimal(paid["dau_tu_ke_hoach"]) - Decimal(paid["dau_tu_ke_hoach_nam_truoc"]))} if paid else None,
            "cac_thang": rows[-ROWS:], "nguong": _plain(LOOSE_FROM), "luu_y": NOTE}


def policy_mix(monetary: str | None, fiscal: str | None) -> dict:
    missing = [name for v, name in ((monetary, "nhãn tiền tệ"), (fiscal, "nhãn tài khóa")) if v is None]
    return {"tien_te": monetary, "tai_khoa": fiscal, "mo_ta": None if missing else MIX[(monetary, fiscal)],
            "o_bai_hoc": None if missing else (monetary, fiscal) == ("nới lỏng", "mở rộng"),
            "ly_do": f"Chưa có {' và '.join(missing)}" if missing else None, "luu_y": NOTE_MIX}
