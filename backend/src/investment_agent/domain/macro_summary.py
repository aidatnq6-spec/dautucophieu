"""Bảng tóm tắt vĩ mô (spec 2026-12-20, owner 20/12/2026): the labels the blocks of Vĩ mô already give, one row each with its main figure and
period. Takes the blocks' own results: no threshold, score or overall verdict of its own. Pure: no I/O, no recommendation."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

NOTE = ("Nhãn và ngưỡng lấy nguyên từ các khối của trang này, không tính lại. Các dòng có kỳ số liệu khác nhau nên không cộng thành một điểm chung. "
        "Chỉ mô tả, không khuyến nghị mua bán.")


def _num(value: str) -> str:
    return value.replace("-", "−").replace(".", ",")


def _signed(value: str) -> str:
    return _num(value) if Decimal(value) <= 0 else f"+{_num(value)}"


def _dmy(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def _row(id_: str, name: str, *, label=None, warn=False, text=None, period=None, day=None, reason=None) -> dict:
    return {"id": id_, "ten": name, "nhan": label, "canh_bao": warn, "so": text, "ky": period, "ngay": day, "ly_do": reason}


def _money(money: dict) -> dict:
    one = money["lien_ngan_hang"]["mot_thang"]
    if one["ngay"] is None:
        return _row("tien_te", "Tiền tệ", reason=money["ly_do_nhan"])
    text = f"Liên ngân hàng 1 tháng {_num(one['gia_tri'])}%"
    if one["thay_doi"] is not None:
        text += f", {_signed(one['thay_doi'])} điểm so với {money['so_phien']} phiên trước"
    return _row("tien_te", "Tiền tệ", label=money["nhan"], text=text, period=_dmy(one["ngay"]), day=one["ngay"], reason=money["ly_do_nhan"])


def _fiscal(view: dict) -> dict:
    if not view.get("nhan"):
        return _row("tai_khoa", "Tài khóa", reason=view.get("ly_do") or view["ly_do_nhan"])
    month, basis = view["thang_nhan"], view["can_cu_nhan"]
    return _row("tai_khoa", "Tài khóa", label=view["nhan"], period=f"tháng {month[5:7]}/{month[:4]}", day=month,
                text=f"Tổng chi ngân sách {_signed(basis['chi_cung_ky'])}%, vốn đầu tư từ ngân sách {_signed(basis['dau_tu_cung_ky'])}% so với cùng kỳ")


def _curve(spread: dict) -> dict:
    last, since = spread["moi_nhat"], spread["dao_nguoc_tu"]
    if last is None:
        return _row("duong_lai_suat", "Đường lãi suất", reason=spread["ly_do"])

    def gap(key: str, start: str | None) -> str:
        return f"{_signed(last[key])} điểm" + (f" (đảo ngược từ {_dmy(start)})" if start else "")
    inverted = bool(since["mot_thang"] or since["qua_dem"])
    return _row("duong_lai_suat", "Đường lãi suất", label="đảo ngược" if inverted else "không đảo ngược", warn=inverted, period=_dmy(last["ngay"]), day=last["ngay"],
                text=f"TPCP 10 năm {_num(last['tpcp_10y'])}%; chênh với liên ngân hàng 1 tháng {gap('chenh_mot_thang', since['mot_thang'])}, "
                     f"với qua đêm {gap('chenh_qua_dem', since['qua_dem'])}")


def _corridor(view: dict) -> dict:
    sessions = view.get("cac_phien")
    if not sessions:
        return _row("hanh_lang", "Hành lang lãi suất", reason=view.get("ly_do") or view["ly_do_nhan"])
    last = sessions[-1]
    return _row("hanh_lang", "Hành lang lãi suất", label=view["nhan"], warn=view["nhan"] == "căng thẳng", period=_dmy(last["ngay"]), day=last["ngay"],
                reason=view["ly_do_nhan"], text=f"Qua đêm {_num(last['lai_suat'])}% so với trần {_num(last['tran'])}%; "
                                                f"vượt trần {view['so_phien_vuot']}/{view['so_phien']} phiên gần nhất")


def _credit(credit: dict) -> dict:
    both = credit.get("so_sanh")
    if not both:
        return _row("tin_dung", "Tín dụng so với M2", reason=credit.get("ly_do") or credit["ly_do_so_sanh"])
    warn, month = credit["canh_bao"] is not None, both["thang"]
    return _row("tin_dung", "Tín dụng so với M2", label="vượt ngưỡng cảnh báo" if warn else "dưới ngưỡng cảnh báo", warn=warn,
                period=f"tháng {month[5:7]}/{month[:4]}", day=month,
                text=f"Tín dụng {_signed(both['tin_dung'])}%, M2 {_signed(both['m2'])}% so với cuối năm trước; chênh {_signed(both['chenh'])} điểm")


def _shock(view: dict) -> dict:
    now = view["hien_tai"]
    if now is None:
        return _row("cu_soc", "Cú sốc cung – cầu", reason=view["ly_do_quy"] or "Chưa có quý nào so được với quý liền trước")
    year, month = int(now["ky"][:4]), 3 * int(now["ky"][-1])
    end = date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)
    return _row("cu_soc", "Cú sốc cung – cầu", label=now["loai"], period=now["ten"], day=end.isoformat(), reason=now["ly_do"],
                text=f"Tăng trưởng GDP {_signed(now['doi_gdp'])} điểm, CPI {_signed(now['doi_cpi'])} điểm so với quý trước")


def _inflation(view: dict) -> dict:
    name = "Lạm phát so với chỉ tiêu"
    if not view["nam"]:
        return _row("lam_phat", name, reason=view["ly_do"])
    now = view["nam"][0]
    text = f"CPI bình quân {_signed(now['cpi_binh_quan'])}%" + (f", chỉ tiêu {_num(now['chi_tieu'])}%" if now["chi_tieu"] is not None else "")
    label = None if now["vuot"] is None else "vượt chỉ tiêu" if now["vuot"] else "chưa vượt chỉ tiêu"
    return _row("lam_phat", name, label=label, warn=bool(now["vuot"]), text=text, period=f"{now['so_thang']} tháng {now['nam']}", day=now["ngay"], reason=now["ly_do"])



def _exchange(p: dict) -> dict:
    parts = []
    if gap := p["chenh_1_tuan"]:
        parts.append(f"Liên ngân hàng 1 tuần trừ SOFR {_signed(gap['chenh'])} điểm, âm {gap['so_phien_am']}/{gap['so_phien']} phiên")
    if p["cach_tran"] is not None:
        parts.append(f"Vietcombank cách trần {_num(p['cach_tran'])}%")
    if p["can_can"]:
        parts.append(f"cán cân tổng thể {p['can_can']['ten']} {_signed(p['can_can']['tong_the'])} tỷ USD")
    return _row("ap_luc_ty_gia", "Áp lực tỷ giá", label=p["nhan"], warn=p["canh_bao"], text="; ".join(parts) or None, reason=p["ly_do"],
                period=_dmy(p["ngay"]) if p["ngay"] else None, day=p["ngay"])


def macro_summary(*, spread: dict, money: dict, fiscal: dict, corridor: dict, credit: dict, shocks: dict, inflation: dict, pressure: dict) -> list[dict]:
    """Each argument is the result of the block of the same name; credit is credit_and_cash(), pressure is fx_pressure()."""
    return [_money(money), _fiscal(fiscal), _curve(spread), _corridor(corridor), _credit(credit["tin_dung"]), _exchange(pressure),
            _shock(shocks), _inflation(inflation)]
