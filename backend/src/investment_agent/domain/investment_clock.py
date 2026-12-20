"""Đồng hồ đầu tư (MAI buổi 5, owner 20/12/2026): the lesson's four phases, read from the same directions and the same 0.5-point threshold as Bốn cú
sốc cung – cầu, beside what HOSE's sectors did in the years of each phase. The lesson's table is a claim and the years are its check: few, and
without the delisted tickers. Pure: no I/O, no forecast, no allocation."""

from __future__ import annotations

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

MIN_TICKERS = 5
# the lesson's own table; "nganh" are ICB level-2 names standing for the sectors it lists
PHASES = {
    "phục hồi": {"gdp": "tăng", "cpi": "giảm", "tai_san": "Cổ phiếu",
                 "bai_ghi": "Ngân hàng, chứng khoán, công nghệ thông tin, bán lẻ và tiêu dùng không thiết yếu, thép",
                 "nganh": ("Ngân hàng", "Dịch vụ tài chính", "Công nghệ Thông tin", "Bán lẻ", "Tài nguyên Cơ bản")},
    "tăng nóng": {"gdp": "tăng", "cpi": "tăng", "tai_san": "Hàng hóa, bất động sản", "bai_ghi": "Công nghiệp, vật liệu cơ bản, dầu khí, hàng hóa",
                  "nganh": ("Hàng & Dịch vụ Công nghiệp", "Tài nguyên Cơ bản", "Hóa chất", "Dầu khí")},
    "đình lạm": {"gdp": "giảm", "cpi": "tăng", "tai_san": "Tiền gửi", "bai_ghi": "Tiện ích (điện, nước, khí đốt), dược phẩm, tiêu dùng thiết yếu",
                 "nganh": ("Điện, nước & xăng dầu khí đốt", "Y tế", "Thực phẩm và đồ uống")},
    "suy thoái": {"gdp": "giảm", "cpi": "giảm", "tai_san": "Trái phiếu", "bai_ghi": "Viễn thông, dược phẩm, tiêu dùng thiết yếu",
                  "nganh": ("Viễn thông", "Y tế", "Thực phẩm và đồ uống")},
}
NOTE = ("Pha xếp theo hướng đổi của GDP và CPI so với kỳ liền trước, cùng ngưỡng 0,5 điểm % với Bốn cú sốc cung – cầu; đổi dưới ngưỡng thì chỉ ghi nghiêng về pha "
        "nào, không xếp pha. Tài sản và ngành theo pha là của bài học. Kết quả thật là trung vị mức tăng giá cả năm của các mã HOSE cùng ngành ICB cấp 2 trừ trung vị "
        "mọi mã HOSE (giá đã điều chỉnh), chỉ tính năm ngành có ít nhất 5 mã. Mỗi pha chỉ có vài năm, thiếu các mã đã hủy niêm yết, và pha của một năm chỉ biết "
        "sau khi năm đó kết thúc: đây là đối chiếu quá khứ, không dự báo và không gợi ý tỷ trọng.")


def _phase(gdp: Decimal, cpi: Decimal) -> str | None:
    if not gdp or not cpi:
        return None
    return ("tăng nóng" if cpi > 0 else "phục hồi") if gdp > 0 else ("đình lạm" if cpi > 0 else "suy thoái")


def _row(r: dict | None) -> dict | None:
    """One period of macro_shock's table as a phase, or the phase it leans to when a figure moved less than the threshold."""
    if r is None or r["doi_gdp"] is None or r["doi_cpi"] is None:
        return None
    way, small = _phase(Decimal(r["doi_gdp"]), Decimal(r["doi_cpi"])), r["ly_do"]
    return {**{k: r[k] for k in ("ky", "ten", "gdp", "cpi", "doi_gdp", "doi_cpi")}, "pha": None if small else way, "nghieng": way if small else None, "ly_do": small}


def year_returns(closes: list[list[str]]) -> dict[int, float]:
    """A year's change from December's last close to the next December's; a year without both is left out."""
    ends = {int(d[:4]): float(v) for d, v in closes if d[5:7] == "12"}  # oldest first: the last close of December stays
    return {y: ends[y] / ends[y - 1] - 1 for y in sorted(ends) if ends.get(y - 1, 0) > 0}


def clock(shocks: dict, returns: dict[str, dict[int, float]], sectors: dict[str, str]) -> dict:
    """shocks: macro_shock.shocks(); returns: ticker -> year_returns(); sectors: ticker -> ICB level-2 name."""
    years = [row for r in shocks["nam"] if (row := _row(r))]
    all_year, by_sector, size = defaultdict(list), defaultdict(lambda: defaultdict(list)), defaultdict(int)
    for s, rows in returns.items():
        if s not in sectors:
            continue
        size[sectors[s]] += 1
        for y, v in rows.items():
            all_year[y].append(v)
            by_sector[sectors[s]][y].append(v)
    market = {y: median(v) for y, v in all_year.items()}
    placed = [(int(r["ky"]), r["pha"] or r["nghieng"], r["pha"] is not None) for r in years if (r["pha"] or r["nghieng"]) and int(r["ky"]) in market]
    table = []
    for name in sorted(size, key=lambda n: (-size[n], n)):
        cells = {}
        for p, lesson in PHASES.items():
            found = [(y, 100 * (median(by_sector[name][y]) - market[y]), clear) for y, q, clear in placed if q == p and len(by_sector[name][y]) >= MIN_TICKERS]
            cells[p] = {"bai_neu": name in lesson["nganh"], "hon": sum(v > 0 for _, v, _ in found), "so_nam": len(found),
                        "nam": [{"nam": y, "chenh": str(Decimal(repr(v)).quantize(Decimal("0.1"), ROUND_HALF_UP)), "ro": clear} for y, v, clear in found]}
        table.append({"nganh": name, "so_ma": size[name], "pha": cells})
    return {"hien_tai": _row(shocks["hien_tai"]), "ly_do_quy": shocks["ly_do_quy"], "nam": years, "cac_pha": PHASES, "nganh": table,
            "so_nam": {p: {"ro": sum(q == p and c for _, q, c in placed), "nghieng": sum(q == p and not c for _, q, c in placed)} for p in PHASES}, "luu_y": NOTE}
