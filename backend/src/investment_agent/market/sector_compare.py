"""So sánh ngành (owner, 26/11/2026): one ticker against its ICB level-2 peers on HOSE, on VNDirect's quarterly ratios.

Shared by the public-data MCP tool so_sanh_nganh and Bảng số tài chính's "Trung vị ngành" column (docs/superpowers/specs/
2026-11-26-so-sanh-nganh-design.md, 2026-11-26-trung-vi-nganh-trang-ma-design.md). Only peers with a figure for the ticker's own
latest quarter count; another quarter never stands in. Medians and quartiles are statistics over VNDirect's figures, the ticker left out.
"""

import json
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from statistics import median, quantiles

from .beta import BetaStore
from .financial_ratios import DISPLAY, INVESTMENT_SERVICES, kind_of

# The ratios the owner chose, in this order (three-year growths added 14/12/2026; payable days 22/12/2026, bài Chỉ số hoạt động HPG)
SECTOR_CODES = ("ROAE_TR_AVG4Q", "ROIC_TR_AVG4Q", "GROSS_MARGIN_TR", "NET_MARGIN_TR", "APP_ASSET_TURNOVER_TR", "DEBT_TO_EQUITY_AQ", "INTEREST_COVERAGE_TR",
                "CURRENT_RATIO_AQ", "DEBT_EBITDA", "CFO_TO_SALES_TR", "DSO_TR_AVG5Q", "DIO_TR_AVG5Q", "DPO_TR_AVG5Q", "CASH_CONVERSION_CYCLE_TR_AVG5Q",
                "NET_SALES_TR_GRYOY", "NET_SALES_TR_GR3YR", "GROSS_PROFIT_TR_GR3YR", "OPERATING_EBITDA_TR_GR3YR", "NET_PROFIT_TR_GRYOY", "NET_PROFIT_TR_GR3YR", "EPS_TR_GR3YR", "CFO_TR_GR3YR", "APP_DIVIDEND_PAID_TR_GR3YR", "APP_OWNERS_EQUITY_AQ_GR3YR", "APP_TOTAL_ASSETS_AQ_GR3YR", "DIVIDEND_PAYOUT_TR")
# Trung vị ngành cho ngân hàng (owner, 27/11/2026): a bank against the other HOSE banks on VNDirect's bank rows of Bảng số tài chính
BANK_CODES = tuple(code for code, _, _ in DISPLAY["bank"])
BANK_NAMES = {code: label for code, label, _ in DISPLAY["bank"]}
# and a securities firm against the other HOSE firms of ICB level 4 "Dịch vụ đầu tư" (owner, 27/11/2026), EVF and the like left out
SECURITIES_CODES = tuple(code for code, _, _ in DISPLAY["securities"])
SECURITIES_NAME = "Dịch vụ đầu tư (chứng khoán)"
OWN = {"bank": (BANK_CODES, BANK_NAMES), "securities": (SECURITIES_CODES, {code: label for code, label, _ in DISPLAY["securities"]}),
       # an insurer against the other HOSE insurers (owner, 27/11/2026), life (BVH) and non-life together: only five on HOSE
       "insurance": (tuple(code for code, _, _ in DISPLAY["insurance"]), {code: label for code, label, _ in DISPLAY["insurance"]})}
MIN_PEERS = 3
# Trung vị ngành cấp 4 (owner, 28/11/2026): a general company is set against its ICB level-4 group when at least this many other
# tickers of it have a ratios file, else its level-3 group (when narrower than level 2) on the same rule, else its level-2 sector;
# chosen once per ticker, so every quarter uses the same group
MIN_NARROW_PEERS = 5
NOTE = ("So với các doanh nghiệp cùng ngành ICB cấp 2 trên HOSE có số ở đúng quý này; trung vị và tứ phân vị là phép tính thống kê "
        "trên số VNDirect, không gồm mã đang xem. Không gắn nhãn tốt hay xấu: cao hơn không phải lúc nào cũng tốt (nợ vay, số "
        "ngày phải thu, tồn kho, phải trả). Tỷ lệ ở dạng thập phân (0,08 là 8%); số ngày là ngày; hệ số là lần.")
_SYMBOL = re.compile(r"^[A-Z0-9]{3,10}$")


def _missing(reason: str) -> dict:
    return {"thieu": True, "ly_do": reason}


def no_sector_reason(listing: dict, symbol: str) -> str:
    """Why a ticker has no ICB sector; a newly listed one VNDirect has not classified yet says when it was listed (28/11/2026)."""
    listed = (listing.get("listed_dates") or {}).get(symbol)
    try:
        when = date.fromisoformat(str(listed)).strftime("%d/%m/%Y") if listed else None
    except ValueError:
        when = None
    if when is None:
        return f"Chưa có ngành ICB của {symbol} trong danh sách HOSE."
    return f"Chưa có ngành ICB của {symbol} trong danh sách HOSE: mã mới niêm yết ngày {when}, VNDirect chưa phân ngành."


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _num(v) -> Decimal | None:
    try:
        d = Decimal(str(v))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return d if d.is_finite() else None


def _plain(d: Decimal) -> str:
    return format(d.normalize(), "f")


def compare_sector(data_dir: Path, symbol: str, codes: tuple[str, ...] | None = None) -> dict:
    """codes: None for the ticker's own set (BANK_CODES for a bank, SECURITIES_CODES for a securities firm, SECTOR_CODES otherwise)."""
    root = Path(data_dir)
    found = _group(root, symbol, codes)
    if "thieu" in found:
        return found
    kind, folder, codes, peers, code, sector, level = (found[k] for k in ("kind", "folder", "codes", "peers", "code", "sector", "level"))
    own = _json(root / folder / f"{symbol}.json")
    quarters = [q for q, v in ((own or {}).get("quarters") or {}).items() if any(c in v for c in codes)]
    if not quarters:
        return _missing(f"Chưa có chỉ số tài chính VNDirect của {symbol} trong kho.")
    quarter = max(quarters)
    mine = own["quarters"][quarter]
    return _against(root, symbol, kind, folder, codes, peers, code, sector, own, quarter, mine, level)


def sector_history(data_dir: Path, symbol: str, quarters: list[str], codes: tuple[str, ...] | None = None) -> dict[str, list[str | None]]:
    """Trung vị ngành theo quý (owner, 27/11/2026): each quarter's median of the same peers as compare_sector, each peer counted only for
    a quarter it reported, the ticker left out, at least MIN_PEERS; None for a quarter under that. {} when there is no group to compare."""
    root = Path(data_dir)
    found = _group(root, symbol, codes)
    if "thieu" in found:
        return {}
    records = [rec for s in found["peers"] if _SYMBOL.fullmatch(s) and (rec := _json(root / found["folder"] / f"{s}.json"))]
    out: dict[str, list[str | None]] = {}
    for c in found["codes"]:
        row = []
        for q in quarters:
            values = [v for v in (_num(((r.get("quarters") or {}).get(q) or {}).get(c)) for r in records) if v is not None]
            row.append(_plain(median(values)) if len(values) >= MIN_PEERS else None)
        out[c] = row
    return out


def sector_trend(data_dir: Path, symbol: str, n: int, codes: tuple[str, ...] | None = None) -> dict | None:
    """so_sanh_nganh theo quý (owner, 27/11/2026): the ticker's last n quarters with figures, each ratio's own values beside the sector
    median of the same quarter (sector_history's rule). None when there is no group or no own quarter."""
    root = Path(data_dir)
    found = _group(root, symbol, codes)
    if "thieu" in found:
        return None
    own = ((_json(root / found["folder"] / f"{symbol}.json") or {}).get("quarters") or {})
    quarters = sorted(q for q, v in own.items() if any(c in v for c in found["codes"]))[-n:]
    if not quarters:
        return None
    medians = sector_history(root, symbol, quarters, codes)
    return {"quy": quarters, "chi_so": {c: {"gia_tri": [own[q].get(c) for q in quarters], "trung_vi": medians.get(c, [None] * len(quarters))}
                                        for c in found["codes"]}}


def _group(root: Path, symbol: str, codes: tuple[str, ...] | None) -> dict:
    """The ticker's comparison group: kind, store folder, ratio codes, peer symbols, group code and name; or a reason there is none."""
    if not _SYMBOL.fullmatch(symbol or ""):
        return _missing("Mã không hợp lệ.")
    listing = (_json(root / "hose-listing.json") or {}).get("listing") or {}
    icb, names = listing.get("icb_codes") or {}, listing.get("icb_names") or {}
    code = icb.get(symbol)
    if code is None:
        return _missing(no_sector_reason(listing, symbol))
    sector = names.get(code, code)
    kind = kind_of(sector)
    group = icb
    if kind == "securities":
        level4 = listing.get("icb4_codes")
        if level4 is None:
            return _missing("Chưa có ngành ICB cấp 4 trong danh sách HOSE (danh sách được làm mới ở lượt chạy kế tiếp).")
        if level4.get(symbol) != INVESTMENT_SERVICES:
            return _missing(f"{symbol} không thuộc nhóm Dịch vụ đầu tư (ICB cấp 4, công ty chứng khoán); không có nhóm để so.")
        group, code, sector = level4, INVESTMENT_SERVICES, SECURITIES_NAME
    folder = "financial-ratios-general" if kind is None else "financial-ratios"
    level = 4 if kind == "securities" else 2
    if kind is None:
        def others(codes: dict, c) -> list[str]:
            return [s for s, v in codes.items() if v == c and s != symbol and _SYMBOL.fullmatch(s) and (root / folder / f"{s}.json").is_file()]
        level2 = others(icb, code)
        for lv in (4, 3):
            codes_n = listing.get(f"icb{lv}_codes") or {}
            c = codes_n.get(symbol)
            mates = others(codes_n, c) if c else []
            if len(mates) >= MIN_NARROW_PEERS and (lv == 4 or len(mates) < len(level2)):  # a level 3 no narrower than level 2 is level 2
                group, code, level = codes_n, c, lv
                sector = (listing.get(f"icb{lv}_names") or {}).get(c) or f"ICB {c}"
                break
    return {"kind": kind, "folder": folder, "codes": codes or (OWN[kind][0] if kind else SECTOR_CODES), "code": code, "sector": sector,
            "level": level, "peers": sorted(s for s, c in group.items() if c == code and s != symbol)}


def _against(root: Path, symbol: str, kind, folder: str, codes, peers: list[str], code, sector, own: dict, quarter: str, mine: dict,
             level: int = 2) -> dict:
    rows, no_file, no_quarter = {}, 0, 0
    for s in peers:
        rec = _json(root / folder / f"{s}.json") if _SYMBOL.fullmatch(s) else None
        if not rec:
            no_file += 1
        elif quarter not in (rec.get("quarters") or {}):
            no_quarter += 1
        else:
            rows[s] = rec["quarters"][quarter]
    out = []
    for c in codes:
        value = _num(mine.get(c))
        others = [v for v in (_num(r.get(c)) for r in rows.values()) if v is not None]
        item = {"ma_chi_so": c, "ten": OWN[kind][1].get(c, c) if kind else (own.get("names") or {}).get(c, c), "gia_tri": mine.get(c)}
        if value is None:
            out.append({**item, "trung_vi": None, "so_doanh_nghiep": len(others), "ly_do": f"{symbol} chưa có số quý này"})
            continue
        if len(others) < MIN_PEERS:
            out.append({**item, "trung_vi": None, "so_doanh_nghiep": len(others), "ly_do": f"Dưới {MIN_PEERS} doanh nghiệp cùng ngành có số quý này"})
            continue
        q1, _, q3 = quantiles(others, n=4, method="inclusive")
        rank = 1 + sum(1 for v in others if v > value)
        out.append({**item, "trung_vi": _plain(median(others)), "phan_vi_25": _plain(q1), "phan_vi_75": _plain(q3),
                    "so_doanh_nghiep": len(others), "thu_hang": f"{rank}/{len(others) + 1} (cao xuống thấp)"})
    note = NOTE.replace("ICB cấp 2", "ICB cấp 4 (Dịch vụ đầu tư)") if kind == "securities" else NOTE.replace("ICB cấp 2", f"ICB cấp {level}")
    extra = {"dinh_vi": positioning(out), "thi_phan": market_share(root, folder, symbol, peers),
             "cau_truc_von": capital_structure(symbol, quarter, mine, rows),
             "dupont": dupont_vs_sector(symbol, quarter, mine, rows), "beta_nganh": _beta_view(root, symbol, quarter, mine, rows)} if kind is None else {}
    return {**extra, "ma": symbol, "nganh": sector, "ma_nganh": code, "cap_nganh": level, "quy": quarter, "nguon": own.get("source"), "lay_luc": own.get("fetched_at"),
            "so_doanh_nghiep_nganh": len(peers), "chua_co_quy_nay": no_quarter, "chua_co_chi_so": no_file, "chi_so": out, "luu_y": note}


# Cấu trúc vốn tối ưu (owner, 15/12/2026; CGBA buổi 4 phần V): debt ÷ (debt + equity), from VNDirect's debt-to-equity, against the median
# of the peers' at the same quarter; the optimum itself needs the WACC and the business risk, which no public source gives, so the
# sector's median stands as the mark. Over-leveraged from OCS_OVER above it, room to borrow at OCS_UNDER of it or below; over-leveraged
# with four-quarter interest cover under OCS_COVER (or negative: EBIT below zero) is at risk of bankruptcy. Shown on Định giá only.
OCS_OVER, OCS_UNDER, OCS_COVER = Decimal("0.15"), Decimal("0.5"), Decimal("1.5")
DEBT_EQUITY, COVER, DIVIDEND = "DEBT_TO_EQUITY_AQ", "INTEREST_COVERAGE_TR", "DIVIDEND_PAID_TR"
OCS_NOTE = ("Khung cấu trúc vốn tối ưu (CGBA buổi 4): tỷ lệ nợ là vay ÷ (vay + vốn chủ) theo số VNDirect. Mức tối ưu thật phụ thuộc chi phí "
            "vốn (WACC) và rủi ro kinh doanh, không có nguồn công khai, nên lấy trung vị ngành làm mốc: vay quá mức khi cao hơn trung vị từ "
            "15 điểm %, còn dư địa khi từ nửa trung vị trở xuống; có nguy cơ phá sản khi vay quá mức mà khả năng trả lãi 4 quý dưới 1,5 lần "
            "hoặc EBIT âm. Cổ tức tiền mặt là số đã chi trong 4 quý.")


def _debt_ratio(row: dict) -> Decimal | None:
    de = _num(row.get(DEBT_EQUITY))
    return None if de is None or de < 0 else (de / (1 + de)).quantize(Decimal("0.0001"))


def _bn_vn(d: Decimal) -> str:
    return f"{_vn(d / Decimal(10) ** 9, 0)} tỷ"


def capital_structure(symbol: str, quarter: str, mine: dict, rows: dict[str, dict]) -> dict:
    """Over-leveraged (at risk of bankruptcy or not), room to borrow, or near the sector, with what the lesson says to do."""
    out = {"quy": quarter, "ty_le_no": None, "trung_vi_nganh": None, "so_doanh_nghiep": 0, "nhom": None, "cau": None, "canh_bao": False,
           "luu_y": OCS_NOTE}
    de = _num(mine.get(DEBT_EQUITY))
    if de is None:
        return {**out, "ly_do": f"{symbol} chưa có vay ÷ vốn chủ quý {_dmy(quarter)}"}
    if de < 0:
        return {**out, "ly_do": "Vay ÷ vốn chủ âm (vốn chủ âm): không tính được tỷ lệ nợ"}
    others = [r for r in (_debt_ratio(row) for row in rows.values()) if r is not None]
    ratio = _debt_ratio(mine)
    out.update(ty_le_no=_plain(ratio), so_doanh_nghiep=len(others))
    if len(others) < MIN_PEERS:
        return {**out, "ly_do": f"Dưới {MIN_PEERS} doanh nghiệp cùng ngành có vay ÷ vốn chủ quý này"}
    mid = Decimal(median(others)).quantize(Decimal("0.0001"))
    out.update(trung_vi_nganh=_plain(mid), ly_do=None)
    if ratio <= mid * OCS_UNDER:
        return {**out, "nhom": "Còn dư địa đòn bẩy",
                "cau": "Theo bài, có thể vay thêm để tài trợ dự án mở rộng; lãi vay thấp và đòn bẩy giúp ROE tăng mạnh (HPG 2017–2018)."}
    if ratio < mid + OCS_OVER:
        return {**out, "nhom": "Gần mức của ngành"}
    cover, paid = _num(mine.get(COVER)), _num(mine.get(DIVIDEND))
    pays = paid is not None and paid > 0
    if cover is None:
        return {**out, "nhom": "Vay quá mức", "cau": "Chưa có khả năng trả lãi 4 quý (VNDirect) để xét nguy cơ phá sản."}
    if cover < OCS_COVER:
        return {**out, "nhom": "Vay quá mức, có nguy cơ phá sản", "canh_bao": True,
                "cau": f"Khả năng trả lãi 4 quý {_vn(cover, 1)} lần: lợi nhuận hoạt động gần như chỉ đủ trả lãi; theo bài, bán bớt tài sản, "
                       "hoán đổi nợ thành cổ phần, thương lượng với chủ nợ (bài học HAG, HNG)."
                       + (f" Vẫn chia cổ tức tiền mặt {_bn_vn(paid)} trong 4 quý." if pays else "")}
    if pays:
        return {**out, "nhom": "Vay quá mức, không có nguy cơ phá sản", "canh_bao": True,
                "cau": f"Vay quá mức mà vẫn chia cổ tức tiền mặt {_bn_vn(paid)} trong 4 quý: theo bài, nên giữ lại lợi nhuận; có dự án tốt "
                       "thì phát hành thêm cổ phần, không có thì trả bớt nợ gốc để kéo tỷ lệ nợ về mức tối ưu."}
    return {**out, "nhom": "Vay quá mức, không có nguy cơ phá sản",
            "cau": "Không chia cổ tức tiền mặt trong 4 quý: đúng hướng của bài (giữ lợi nhuận để trả nợ hay tài trợ dự án)."}


# DuPont so với ngành (bài Phân tích DuPont, owner 22/12/2026): the ticker's three factors against the medians of its sector at the same
# quarter, from VNDirect's four-quarter net margin and asset turnover and equity over assets (leverage = its inverse); the factor whose
# log ratio to the median is largest in the direction of the ROE gap explains most of it. Above the median mainly on leverage gets a
# yellow label: borrowing more than the sector, not running the business better.
DUPONT_CODES = (("biên ròng", "NET_MARGIN_TR"), ("vòng quay tài sản", "APP_ASSET_TURNOVER_TR"), ("đòn bẩy", "EQUITY_TO_ASSET_AQ"))
DUPONT_NOTE = ("DuPont so với ngành: ROE 4 quý = biên ròng 4 quý × vòng quay tổng tài sản 4 quý × đòn bẩy (tổng tài sản ÷ vốn chủ, nghịch đảo "
               "vốn chủ trên tổng tài sản của VNDirect), mỗi nhân tố so với trung vị các mã cùng ngành ở cùng quý; nhân tố chính là nhân tố lệch "
               "trung vị nhiều nhất (theo tỷ lệ) theo chiều ROE lệch. Số VNDirect dùng bình quân khác nhau nên tích ba nhân tố có thể lệch ROAE vài "
               "điểm %. Chỉ là gợi ý đọc.")
DUPONT_LABEL = "ROE nhờ đòn bẩy: vay nhiều hơn ngành chứ không phải kinh doanh hiệu quả hơn; đọc cùng khả năng trả lãi và cấu trúc vốn"
# owner, 22/12/2026: a lead on leverage whose interest-bearing share of liabilities is below the sector's leans on customers' and
# suppliers' money rather than loans
DUPONT_LABEL_NON_INTEREST = ("ROE nhờ đòn bẩy, nghiêng về nợ không chịu lãi (người mua trả trước, phải trả người bán): đọc thuyết minh hai "
                             "khoản này và doanh thu chưa thực hiện")


def _factor(row: dict, code: str) -> Decimal | None:
    v = _num(row.get(code))
    if code == "EQUITY_TO_ASSET_AQ":
        return None if v is None or v <= 0 else 1 / v
    return v


def _debt_share(row: dict) -> Decimal | None:
    """Interest-bearing debt over liabilities (owner, 22/12/2026): debt ÷ equity over liabilities ÷ equity, which is assets ÷ equity − 1;
    tells borrowed leverage from customers' prepayments and suppliers' credit. None without both ratios or with no liabilities."""
    de, ea = _num(row.get("DEBT_TO_EQUITY_AQ")), _num(row.get("EQUITY_TO_ASSET_AQ"))
    if de is None or ea is None or ea <= 0 or de < 0 or 1 / ea - 1 <= 0:
        return None
    return (de / (1 / ea - 1)).quantize(Decimal("0.0001"), ROUND_HALF_UP)


def _num_text(d: Decimal, places: int = 2) -> str:
    return _plain(d.quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP))


def dupont_vs_sector(symbol: str, quarter: str, mine: dict, rows: dict[str, dict]) -> dict:
    out = {"quy": quarter, "roe": mine.get("ROAE_TR_AVG4Q"), "roe_trung_vi": None, "so_doanh_nghiep": 0, "nhan_to": [], "chu_yeu": None,
           "vay_tren_no": None, "vay_tren_no_trung_vi": None, "cau": None, "canh_bao": False, "nhan": None, "luu_y": DUPONT_NOTE, "ly_do": None}
    roe = _num(mine.get("ROAE_TR_AVG4Q"))
    own = {name: _factor(mine, code) for name, code in DUPONT_CODES}
    if roe is None or any(v is None for v in own.values()):
        return {**out, "ly_do": f"{symbol} chưa có đủ ROAE, biên ròng, vòng quay và vốn chủ trên tổng tài sản quý {_dmy(quarter)}"}
    peers = [r for r in rows.values() if _num(r.get("ROAE_TR_AVG4Q")) is not None and all(_factor(r, c) is not None for _, c in DUPONT_CODES)]
    out["so_doanh_nghiep"] = len(peers)
    if len(peers) < MIN_PEERS:
        return {**out, "ly_do": f"Dưới {MIN_PEERS} doanh nghiệp cùng ngành có đủ ba nhân tố quý này"}
    mid_roe = Decimal(median(_num(r["ROAE_TR_AVG4Q"]) for r in peers))
    mids = {name: Decimal(median(_factor(r, code) for r in peers)) for name, code in DUPONT_CODES}
    own_debt, peer_debt = _debt_share(mine), [d for d in (_debt_share(r) for r in peers) if d is not None]
    mid_debt = Decimal(median(peer_debt)) if len(peer_debt) >= MIN_PEERS else None
    out.update(vay_tren_no=None if own_debt is None else _plain(own_debt), vay_tren_no_trung_vi=None if mid_debt is None else _plain(mid_debt))
    out.update(roe_trung_vi=_plain(mid_roe), nhan_to=[{"nhan_to": n, "gia_tri": _num_text(own[n]) if n != "biên ròng" else _plain(own[n]),
                                                       "trung_vi": _num_text(mids[n]) if n != "biên ròng" else _plain(mids[n])} for n, _ in DUPONT_CODES])
    if roe <= 0 or own["biên ròng"] <= 0 or mids["biên ròng"] <= 0 or mid_roe <= 0:
        return {**out, "ly_do": "Mã hoặc trung vị ngành đang lỗ (ROE hay biên ròng không dương): không tách được theo tỷ lệ"}
    if roe == mid_roe:
        return {**out, "cau": f"ROE 4 quý {_pct(roe)} bằng trung vị ngành."}
    above = roe > mid_roe
    logs = {n: (own[n] / mids[n]).ln() for n in own}
    main = max(logs, key=logs.get) if above else min(logs, key=logs.get)
    shown = (lambda d: _pct(d)) if main == "biên ròng" else (lambda d: f"{_vn(d, 2)} lần")
    lever = above and main == "đòn bẩy"
    label = (DUPONT_LABEL_NON_INTEREST if own_debt is not None and mid_debt is not None and own_debt < mid_debt else DUPONT_LABEL) if lever else None
    return {**out, "chu_yeu": main, "canh_bao": lever, "nhan": label,
            "cau": f"ROE 4 quý {_pct(roe)} {'cao' if above else 'thấp'} hơn trung vị ngành {_pct(mid_roe)} chủ yếu {'nhờ' if above else 'do'} "
                   f"{main} ({shown(own[main])}, ngành {shown(mids[main])})" + (_debt_words(own_debt, mid_debt) if main == "đòn bẩy" else "") + "."}


def _debt_words(own: Decimal | None, mid: Decimal | None) -> str:
    if own is None:
        return "; chưa có nợ vay ÷ vốn chủ để tách phần vay chịu lãi"
    sector = f" (ngành {_pct(mid)})" if mid is not None else ""
    return f"; vay chịu lãi chiếm {_pct(own)} nợ phải trả{sector}, phần còn lại là nợ không chịu lãi như người mua trả trước, phải trả người bán"


# Định vị chiến lược (owner, 15/12/2026; CGBA buổi 2, mục 7, Porter's three generic strategies): gross margin and asset turnover against
# the sector's medians. A cost leader sells cheap and turns its assets fast; a differentiator sells dear on fewer turns; below on both is
# the lesson's "stuck in the middle". The figures only hint; the annual report's strategy section decides.
GROUPS = {("cao", "thấp"): "Gần chiến lược khác biệt hóa", ("thấp", "cao"): "Gần chiến lược chi phí thấp",
          ("cao", "cao"): "Vượt trội cả biên và vòng quay", ("thấp", "thấp"): "Kẹt ở giữa (biên và vòng quay đều thấp hơn ngành)"}
POSITIONING_NOTE = ("Chỉ là gợi ý từ số theo mô hình ba chiến lược tổng quát của Porter (CGBA buổi 2): biên gộp 4 quý và vòng quay tổng tài sản "
                    "4 quý so với trung vị ngành; bằng trung vị tính là cao. Ngành có nhiều mảng hay mã đang đầu tư lớn (tài sản tăng trước doanh "
                    "thu) dễ lệch; đọc chiến lược trong báo cáo thường niên để kết luận.")


def positioning(rows: list[dict]) -> dict:
    """The ticker's place on gross margin and asset turnover against its sector's medians, from compare_sector's rows; a reason when
    either has no figure or no median."""
    by = {r["ma_chi_so"]: r for r in rows}
    sides, out, far = {}, {"luu_y": POSITIONING_NOTE}, []
    for key, code, name in (("bien_gop", "GROSS_MARGIN_TR", "biên gộp"), ("vong_quay", "APP_ASSET_TURNOVER_TR", "vòng quay tổng tài sản")):
        r = by.get(code) or {}
        value, mid = _num(r.get("gia_tri")), _num(r.get("trung_vi"))
        if value is None or mid is None:
            return {**out, "nhom": None, "ly_do": f"Thiếu {name} của mã hoặc trung vị ngành quý này", "canh_bao": None}
        sides[key] = "cao" if value >= mid else "thấp"
        out |= {key: sides[key], f"{key}_gia_tri": r["gia_tri"], f"{key}_trung_vi": r["trung_vi"]}
        q1, q3 = _num(r.get("phan_vi_25")), _num(r.get("phan_vi_75"))
        if q1 is not None and q3 is not None and not q1 - FENCE * (q3 - q1) <= value <= q3 + FENCE * (q3 - q1):
            show = _pct if key == "bien_gop" else _times
            far.append(f"{name.capitalize()} {show(value)} nằm xa ngoài khoảng của ngành (tứ phân vị {show(q1)}–{show(q3)})")
    warning = ("; ".join(far) + ": nhóm so sánh có thể không cùng mô hình kinh doanh (ví dụ doanh nghiệp sản xuất tích hợp giữa các doanh "
               "nghiệp thương mại), nhãn định vị dễ sai") if far else None
    return {**out, "nhom": GROUPS[(sides["bien_gop"], sides["vong_quay"])], "ly_do": None, "canh_bao": warning}


FENCE = Decimal("1.5")  # Tukey's fences: beyond a quartile by more than 1,5 times the spread between the quartiles


def _vn(d: Decimal, places: int) -> str:
    text = format(d.quantize(Decimal(1).scaleb(-places)), "f")
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return text.replace(".", ",")


def _pct(d: Decimal) -> str:
    return f"{_vn(d * 100, 1)}%"


def _times(d: Decimal) -> str:
    return f"{_vn(d, 2)} lần"


# Thị phần trong ngành (owner, 15/12/2026; CGBA buổi 3 mục 6.2, PIMS): the ticker's four-quarter net sales over those of every HOSE ticker of
# its comparison group, itself included. A peer without sales would shrink the total, so a quarter counts only when every peer has sales;
# the latest such quarter among the ticker's last SHARE_LOOKBACK with sales. The lesson leaves 35–40% out: a zone of its own (owner).
SALES, SHARE_LOOKBACK = "NET_SALES_TR", 4
SHARE_ZONES = ((Decimal("0.10"), "Khởi đầu (dưới 10%)"), (Decimal("0.20"), "Tăng tốc (10–20%)"),
               (Decimal("0.35"), "Vùng nguy hiểm (20–35%): đối thủ lớn dễ đáp trả bằng giá và khuyến mại, lợi nhuận dễ chững"),
               (Decimal("0.40"), "Chuyển tiếp (35–40%): sắp tới ngưỡng chi phối"),
               (None, "Chi phối (từ 40%): dễ áp đặt giá bán và ép giá nhà cung ứng"))
SHARE_NOTE = ("Thị phần trong nhóm mã HOSE cùng ngành (doanh thu thuần 4 quý), không phải thị phần cả thị trường: doanh nghiệp chưa niêm yết, "
              "niêm yết sàn khác và hàng nhập khẩu không được tính, nhóm ngành ICB có thể gộp nhiều mô hình kinh doanh. Vùng theo mô hình PIMS "
              "(CGBA buổi 3): lợi nhuận thường chững ở 20–35% và bùng nổ khi vượt 40%.")


# PIMS và trọng tâm (owner, 15/12/2026; CGBA buổi 3 mục 5 và 6.2): in the danger zone, a ticker still pushing scale (four-quarter sales up
# FOCUS_SALES or more on a year before) is told its profit tends to stall. The cuts are Trọng tâm's on the statements
# (valuation/statement_table, a test keeps them equal), read here from VNDirect's ratios of the share's quarter.
FOCUS_SALES, FOCUS_MARGIN = Decimal("0.10"), Decimal("0.01")
FOCUS = {(True, True): "Cả hai", (True, False): "Quy mô", (False, True): "Hiệu quả", (False, False): "Chưa rõ"}
DANGER = SHARE_ZONES[2][1]


def _signed_vn(d: Decimal, places: int) -> str:
    return ("+" if d > 0 else "−" if d < 0 else "") + _vn(abs(d), places)


def _focus_note(records: dict, symbol: str, q: str, zone: str) -> dict:
    """Trọng tâm of the share's quarter from the ticker's ratios, and the reminder when it pushes scale in the danger zone."""
    now = (records.get(symbol) or {}).get(q) or {}
    then = (records.get(symbol) or {}).get(_years_before(q, 1)) or {}
    growth, m1, m0 = _num(now.get("NET_SALES_TR_GRYOY")), _num(now.get("GROSS_MARGIN_TR")), _num(then.get("GROSS_MARGIN_TR"))
    if growth is None:
        return {"trong_tam": None, "nhac": None}
    scale = growth >= FOCUS_SALES
    change = None if m1 is None or m0 is None else m1 - m0
    focus = FOCUS[(scale, change >= FOCUS_MARGIN)] if change is not None else None
    if not (scale and zone == DANGER):
        return {"trong_tam": focus, "nhac": None}
    margin = "biên gộp chưa có số cùng kỳ" if change is None else f"biên gộp {_signed_vn(change * 100, 1)} điểm %"
    return {"trong_tam": focus, "nhac": f"Ở vùng nguy hiểm mà vẫn đẩy quy mô (doanh thu 4 quý {_signed_vn(growth * 100, 1)}% so cùng kỳ, {margin}): "
                                         "theo PIMS (CGBA buổi 3), đối thủ lớn dễ đáp trả bằng giá và khuyến mại, chi phí giành khách tăng, "
                                         "lợi nhuận dễ chững; xem biên gộp các quý tới."}


# Ma trận BCG (owner, 15/12/2026; CGBA buổi 4 phần III): relative share = the ticker's four-quarter sales over its largest peer's, high from
# BCG_SHARE; sector growth = the group's four-quarter sales, the ticker included, over the same quarter a year before, high from BCG_GROWTH
# (the lesson's 10%/năm, nominal). Read at the share's quarter, so every peer has sales then; a peer without sales a year before leaves
# the growth unknown, as a missing peer leaves the share. Shown on Định giá only (owner), not by so_sanh_nganh.
BCG_SHARE, BCG_GROWTH = Decimal("1"), Decimal("0.10")
BCG = {(True, True): ("Ngôi sao", "Máy hút tiền: dẫn đầu một ngành tăng nhanh, phải liên tục đầu tư mở rộng để giữ vị trí; dừng đầu tư thì "
                                  "đối thủ dễ giành phần tăng thêm và mã tụt xuống Dấu hỏi."),
       (False, True): ("Dấu hỏi", "Ngành tăng nhanh mà thua đối thủ lớn nhất: hoặc dồn lực đầu tư giành thị phần để lên Ngôi sao, hoặc rút "
                                  "lui, thoái vốn mảng này để giữ vốn."),
       (True, False): ("Bò sữa", "Máy sinh tiền: dẫn đầu một ngành tăng chậm, ít cần đầu tư mới, thường thu hoạch bằng cổ tức tiền mặt; khó "
                                 "quay lại tăng trưởng nhanh, việc chính là kéo dài giai đoạn trưởng thành."),
       (False, False): ("Con chó", "Thua đối thủ lớn nhất trong một ngành tăng chậm: lợi nhuận mỏng, không đi thẳng sang Bò sữa được; lối ra "
                                   "là đổi mới để mở thị trường mới.")}
BCG_NOTE = ("Ma trận BCG (CGBA buổi 4): thị phần tương đối là doanh thu 4 quý của mã chia cho của mã lớn nhất còn lại trong nhóm mã HOSE cùng "
            "ngành (cao từ 1 lần); tăng trưởng ngành là doanh thu 4 quý cộng lại của cả nhóm so cùng kỳ năm trước (cao từ 10%), số danh "
            "nghĩa chưa trừ lạm phát. Bài dùng ma trận cho từng mảng sản phẩm; doanh nghiệp nhiều mảng hay nhóm ngành gộp nhiều mô hình dễ lệch.")


def _bcg(records: dict, symbol: str, peers: list[str], q: str) -> dict:
    """The BCG cell at the share's quarter, with both axes; a reason where the growth or the rival is missing."""
    mine = _sales_of(records, symbol, q)
    rivals = sorted(((_sales_of(records, s, q), s) for s in peers), key=lambda x: (-x[0], x[1]))
    out = {"quy": q, "o": None, "chien_luoc": None, "thi_phan_tuong_doi": None, "doi_thu_lon_nhat": None, "tang_truong_nganh": None,
           "luu_y": BCG_NOTE}
    if not rivals or rivals[0][0] <= 0:
        return {**out, "ly_do": "Không có mã cùng ngành có doanh thu 4 quý dương để so"}
    relative = (mine / rivals[0][0]).quantize(Decimal("0.0001"))
    out.update(thi_phan_tuong_doi=_plain(relative), doi_thu_lon_nhat=rivals[0][1])
    before = _years_before(q, 1)
    missing = [s for s in [symbol, *peers] if _sales_of(records, s, before) is None]
    if missing:
        return {**out, "ly_do": f"Thiếu doanh thu 4 quý cùng kỳ năm trước (quý {_dmy(before)}) của {len(missing)} mã: {', '.join(missing)}"}
    then = sum(_sales_of(records, s, before) for s in [symbol, *peers])
    if then <= 0:
        return {**out, "ly_do": f"Tổng doanh thu 4 quý của ngành quý {_dmy(before)} không dương"}
    now = mine + sum(v for v, _ in rivals)
    growth = (now / then - 1).quantize(Decimal("0.0001"))
    cell, plan = BCG[(relative >= BCG_SHARE, growth >= BCG_GROWTH)]
    return {**out, "o": cell, "chien_luoc": plan, "tang_truong_nganh": _plain(growth), "ly_do": None}


# Dòng tiền khớp ô BCG (owner, 15/12/2026; CGBA buổi 4 phần III và V): the four quarters to the BCG quarter from the statements (đồng).
# Ngôi sao must invest beyond upkeep (capex over depreciation); Bò sữa must harvest (cash from operations positive and cash dividends
# paid); Dấu hỏi is only told which road it is on; Con chó is warned when its cash from operations is negative.
BCG_FIELDS = {"Ngôi sao": ("capex", "depreciation"), "Dấu hỏi": ("capex", "depreciation"), "Bò sữa": ("cfo", "dividends_paid"),
              "Con chó": ("cfo",)}
BCG_FIELD_NAMES = {"capex": "capex", "depreciation": "khấu hao", "cfo": "tiền từ kinh doanh", "dividends_paid": "cổ tức đã trả"}
_BN = Decimal(10) ** 9


def _bn(d: Decimal) -> str:
    return ("−" if d < 0 else "") + f"{_vn(abs(d) / _BN, 0)} tỷ"


def bcg_cash(bcg: dict | None, quarters: dict) -> dict | None:
    """Whether the four quarters' cash flows fit the BCG cell; None without a cell or without statements for the ticker."""
    if not bcg or not bcg.get("o") or not quarters:
        return None
    q = bcg["quy"]
    year, quarter = int(q[:4]), (int(q[5:7]) + 2) // 3
    keys = [f"{year - (quarter - i <= 0)}-Q{(quarter - i - 1) % 4 + 1}" for i in (3, 2, 1, 0)]
    out = {"tu_quy": keys[0], "den_quy": keys[-1], "cau": None, "khop": None, "canh_bao": False, "ly_do": None}
    cell, sums = bcg["o"], {}
    for key in keys:
        if key not in quarters:
            return {**out, "ly_do": f"Thiếu báo cáo tài chính quý {key}"}
    for field in BCG_FIELDS[cell]:
        values = [_num(quarters[key].get(field)) for key in keys]
        gap = next((key for key, v in zip(keys, values) if v is None), None)
        if gap:
            return {**out, "ly_do": f"Thiếu {BCG_FIELD_NAMES[field]} quý {gap} trong báo cáo tài chính"}
        sums[field] = sum(values)
    if cell in ("Ngôi sao", "Dấu hỏi"):
        spend, wear = -sums["capex"], sums["depreciation"]
        grows, pair = spend > wear, f"capex 4 quý {_bn(spend)}"
        if cell == "Ngôi sao" and grows:
            return {**out, "khop": True, "cau": f"Khớp Ngôi sao: {pair}, lớn hơn khấu hao {_bn(wear)}: đang đầu tư mở rộng."}
        if cell == "Ngôi sao":
            return {**out, "khop": False, "canh_bao": True,
                    "cau": f"Ngôi sao mà không đầu tư mở rộng: {pair}, không vượt khấu hao {_bn(wear)}; dừng đầu tư thì đối thủ dễ "
                           "giành phần tăng thêm (CGBA buổi 4)."}
        if grows:
            return {**out, "cau": f"Dấu hỏi đang dồn lực đầu tư: {pair}, lớn hơn khấu hao {_bn(wear)}."}
        return {**out, "cau": f"Dấu hỏi chưa đầu tư mạnh: {pair}, không vượt khấu hao {_bn(wear)}; xem doanh nghiệp định giành thị phần hay rút lui."}
    cfo = sums["cfo"]
    if cell == "Bò sữa":
        paid = -sums["dividends_paid"]
        if cfo > 0 and paid > 0:
            return {**out, "khop": True, "cau": f"Khớp Bò sữa: tiền từ kinh doanh 4 quý {_bn(cfo)}, trả cổ tức tiền mặt {_bn(paid)}."}
        dividend = f"trả cổ tức tiền mặt {_bn(paid)}" if paid > 0 else "không trả cổ tức tiền mặt"
        return {**out, "khop": False, "canh_bao": True,
                "cau": f"Bò sữa mà không thu hoạch: tiền từ kinh doanh 4 quý {_bn(cfo)}, {dividend}; theo bài, Bò sữa vắt dòng tiền để "
                       "chia cổ tức hay đầu tư mảng mới (CGBA buổi 4)."}
    if cfo < 0:
        return {**out, "khop": False, "canh_bao": True,
                "cau": f"Con chó mà tiền từ kinh doanh 4 quý âm ({_bn(cfo)}): lợi nhuận mỏng mà còn không ra tiền."}
    return {**out, "cau": f"Tiền từ kinh doanh 4 quý dương ({_bn(cfo)})."}


def _zone(share: Decimal) -> str:
    return next(name for cut, name in SHARE_ZONES if cut is None or share < cut)


def _dmy(q: str) -> str:
    return f"{q[8:10]}/{q[5:7]}/{q[:4]}"


def _sales_of(records: dict, symbol: str, q: str) -> Decimal | None:
    return _num(((records.get(symbol) or {}).get(q) or {}).get(SALES))


def _share_at(records: dict, symbol: str, peers: list[str], q: str) -> dict:
    mine = _sales_of(records, symbol, q)
    if mine is None:
        return {"quy": q, "ty_le": None, "vung": None, "ly_do": f"Thiếu doanh thu 4 quý của {symbol} quý {_dmy(q)}"}
    missing = [s for s in peers if _sales_of(records, s, q) is None]
    if missing:
        return {"quy": q, "ty_le": None, "vung": None, "ma_thieu": missing,
                "ly_do": f"Thiếu doanh thu 4 quý của {len(missing)} mã cùng ngành quý {_dmy(q)}: {', '.join(missing)}"}
    total = mine + sum(_sales_of(records, s, q) for s in peers)
    if total <= 0:
        return {"quy": q, "ty_le": None, "vung": None, "ly_do": f"Tổng doanh thu 4 quý của ngành quý {_dmy(q)} không dương"}
    share = (mine / total).quantize(Decimal("0.0001"))
    return {"quy": q, "ty_le": _plain(share), "vung": _zone(share), "doanh_thu": _plain(mine), "tong_nganh": _plain(total), "ly_do": None}


def _years_before(q: str, n: int) -> str:
    return f"{int(q[:4]) - n}{q[4:]}"


def market_share(root: Path, folder: str, symbol: str, peers: list[str]) -> dict:
    """Thị phần trong ngành: the share, its PIMS zone and the same a year and two years before; a reason where there is none."""
    records = {s: (_json(root / folder / f"{s}.json") or {}).get("quarters") or {} for s in [symbol, *peers] if _SYMBOL.fullmatch(s)}
    peers = [s for s in peers if _SYMBOL.fullmatch(s)]
    base = {"so_doanh_nghiep": len(peers) + 1, "luu_y": SHARE_NOTE}
    own = sorted((q for q in records.get(symbol, {}) if _sales_of(records, symbol, q) is not None), reverse=True)[:SHARE_LOOKBACK]
    if not own:
        return {**base, "quy": None, "ty_le": None, "vung": None, "thieu_quy_moi": None, "ly_do": f"{symbol} chưa có doanh thu 4 quý",
                "trong_tam": None, "nhac": None, "bcg": None}
    latest = _share_at(records, symbol, peers, own[0])
    point = next((p for p in (latest, *(_share_at(records, symbol, peers, q) for q in own[1:])) if p["ty_le"] is not None), None)
    if point is None:
        missing = latest.get("ma_thieu") or []
        why = (f"Không có quý nào trong {len(own)} quý gần nhất có số của {symbol} mà mọi mã cùng ngành đều có doanh thu 4 quý "
               f"(quý {_dmy(own[0])} thiếu {len(missing)} mã: {', '.join(missing)})") if missing else latest["ly_do"]
        return {**base, "quy": own[0], "ty_le": None, "vung": None, "thieu_quy_moi": None, "ly_do": why, "trong_tam": None, "nhac": None,
                "bcg": None}
    newer = None if point["quy"] == own[0] else {"quy": own[0], "ma": latest.get("ma_thieu") or []}
    before = {key: {k: v for k, v in _share_at(records, symbol, peers, _years_before(point["quy"], n)).items() if k != "ma_thieu"}
              for key, n in (("mot_nam_truoc", 1), ("hai_nam_truoc", 2))}
    return {**base, **point, "thieu_quy_moi": newer, **before, **_focus_note(records, symbol, point["quy"], point["vung"]),
            "bcg": _bcg(records, symbol, peers, point["quy"])}


# Beta theo ngành (owner, 16/12/2026; CGBA bài 3.2.2a, the lesson's steps 2–3): each peer's beta unlevered on its own debt-to-equity,
# β ÷ (1 + (1 − T) × D/E) with T = 20%, averaged by market cap, then relevered on the ticker's D/E. An alternative to the ticker's own
# beta when that one is not to be trusted (thin trading, a low R²). Betas and market caps are VNDirect's latest (beta-sync); D/E the
# peers' at the ticker's quarter. Peers with negative equity, no market cap or no D/E are left out.
BETA_TAX = Decimal("0.2")
BETA_NOTE = ("Beta theo ngành (CGBA bài 3.2): beta của từng mã cùng ngành bỏ đòn bẩy theo vay ÷ vốn chủ của mã đó (T = 20%), bình quân theo "
             "vốn hóa, rồi tái đòn bẩy theo vay ÷ vốn chủ của mã đang xem. Dùng thay beta riêng khi beta riêng không đáng tin (ít giao dịch). "
             "Beta và vốn hóa theo VNDirect.")


def _beta_view(root: Path, symbol: str, quarter: str, mine: dict, rows: dict[str, dict]) -> dict:
    stored = BetaStore(root).read()
    return sector_beta(symbol, quarter, mine, rows, stored.get("values") or {}, stored.get("market_caps") or {})


def sector_unlevered_beta(peers: list[tuple]) -> Decimal | None:
    """(beta, debt-to-equity, market cap) of each peer → the cap-weighted unlevered beta."""
    total = weighted = Decimal(0)
    for beta, de, cap in peers:
        b, d, c = _num(beta), _num(de), _num(cap)
        weighted += b / (1 + (1 - BETA_TAX) * d) * c
        total += c
    return weighted / total if total > 0 else None


def sector_beta(symbol: str, quarter: str, mine: dict, rows: dict[str, dict], betas: dict, caps: dict) -> dict:
    """The sector's unlevered beta and the ticker's beta relevered on its own D/E, or the reason either is missing."""
    four = Decimal("0.0001")
    own = (betas.get(symbol) or {}).get("beta")
    out = {"quy": quarter, "beta_khong_no_nganh": None, "so_doanh_nghiep": 0, "de": None, "beta_theo_nganh": None,
           "beta_rieng": _plain(_num(own)) if _num(own) is not None else None, "ngay_beta": (betas.get(symbol) or {}).get("date"),
           "ly_do": None, "luu_y": BETA_NOTE}
    peers = []
    for s, row in rows.items():
        b, d, c = _num((betas.get(s) or {}).get("beta")), _num(row.get(DEBT_EQUITY)), _num((caps.get(s) or {}).get("value"))
        if b is not None and d is not None and d >= 0 and c is not None and c > 0:
            peers.append((b, d, c))
    out["so_doanh_nghiep"] = len(peers)
    if len(peers) < MIN_PEERS:
        return {**out, "ly_do": f"Dưới {MIN_PEERS} doanh nghiệp cùng ngành có beta, vốn hóa và vay ÷ vốn chủ"}
    unlevered = sector_unlevered_beta(peers)
    out["beta_khong_no_nganh"] = _plain(unlevered.quantize(four))
    de = _num(mine.get(DEBT_EQUITY))
    if de is None or de < 0:
        return {**out, "ly_do": f"{symbol} chưa có vay ÷ vốn chủ quý {_dmy(quarter)} (hoặc vốn chủ âm) để tái đòn bẩy"}
    return {**out, "de": _plain(de), "beta_theo_nganh": _plain((unlevered * (1 + (1 - BETA_TAX) * de)).quantize(four))}


# P/E, P/B cùng ngành toàn sàn (owner, 16/12/2026; CGBA bài 4.1.3): Định giá tham khảo prices a ticker on the median multiple of every HOSE
# company of its So sánh ngành group (VNDirect's latest P/E and P/B, kept by beta-sync), after leaving out outliers beyond Tukey's fences
# (1,5 quartile ranges), as the lesson drops Vietcombank from its bank set. Under four values nothing is called an outlier.
TUKEY_K, TUKEY_MIN = Decimal("1.5"), 4
PROFIT_DROP = Decimal("0.5")  # four quarters under half the three-year average: P/E high on a sunken profit (owner, 16/12/2026)
SPREAD_MAX = Decimal(3)  # Q3/Q1 above this: the group is too spread to judge a multiple by (owner, 16/12/2026)


def tukey_fences(values: list[Decimal]) -> tuple[Decimal, Decimal] | None:
    """Q1 − 1.5·IQR and Q3 + 1.5·IQR of the logarithms, taken back (owner, 16/12/2026): multiples are positive and skewed right, so the
    fences sit evenly around them and the lower one is never below zero. Positive values only; None under TUKEY_MIN values."""
    if len(values) < TUKEY_MIN:
        return None
    q1, _, q3 = quantiles([v.ln() for v in values], n=4, method="inclusive")
    four = Decimal("0.0001")
    return (q1 - TUKEY_K * (q3 - q1)).exp().quantize(four), (q3 + TUKEY_K * (q3 - q1)).exp().quantize(four)


def spread(values: list[Decimal]) -> Decimal | None:
    """Q3 ÷ Q1 of positive values (TUKEY_MIN at least), to 4 places; None otherwise."""
    if len(values) < TUKEY_MIN:
        return None
    q1, _, q3 = quantiles(values, n=4, method="inclusive")
    return (q3 / q1).quantize(Decimal("0.0001")) if q1 > 0 else None


def tukey(values: list[Decimal]) -> tuple[list[Decimal], int]:
    fences = tukey_fences(values)
    if fences is None:
        return list(values), 0
    kept = [v for v in values if fences[0] <= v <= fences[1]]
    return kept, len(values) - len(kept)


def multiple_gap(own: Decimal | None, values: list[Decimal], kept: list[Decimal], name: str) -> dict:
    """Bội số lệch ngành (owner, 16/12/2026): the ticker's multiple against its peers' Tukey fences; high, low, within, or a reason."""
    fences = tukey_fences(values)
    out = {"own": own if own is not None and own > 0 else None, "median": median(kept) if kept else None,
           "low": fences[0] if fences else None, "high": fences[1] if fences else None, "level": None, "reason": None,
           "roe": None, "roe_median": None, "spread": spread(values), "dispersed": False, "profit_ratio": None}
    if own is None:
        return {**out, "reason": f"Chưa có {name} VNDirect của mã"}
    if own <= 0:
        return {**out, "reason": f"{name} của mã không dương"}
    if fences is None:
        return {**out, "reason": f"Cần ít nhất {TUKEY_MIN} mã cùng nhóm có {name} dương để dựng rào Tukey (có {len(values)})"}
    if out["spread"] is not None and out["spread"] > SPREAD_MAX:
        return {**out, "dispersed": True, "reason": f"Nhóm phân tán rộng (Q3/Q1 = {format(out['spread'].normalize(), 'f').replace('.', ',')} lần, "
                                                    f"trên {SPREAD_MAX}): so sánh {name} kém tin cậy"}
    out["level"] = "high" if own > fences[1] else "low" if own < fences[0] else "within"
    return out


def _explain_by_roe(gap: dict, pe: Decimal, peers: list[str], multiples: dict) -> None:
    """P/B ≈ P/E × ROE (owner, 16/12/2026): a P/B beyond the fences with a P/E inside them is high_roe when the implied ROE (P/B ÷ P/E)
    beats the median implied ROE of the peers with both multiples positive."""
    implied = [pb / pe_ for s in peers if (pe_ := _num((multiples.get(s) or {}).get("pe"))) and pe_ > 0
               and (pb := _num((multiples.get(s) or {}).get("pb"))) and pb > 0]
    if not implied:
        return
    four = Decimal("0.0001")
    gap["roe"], gap["roe_median"] = (gap["own"] / pe).quantize(four), median(implied).quantize(four)
    if gap["roe"] > gap["roe_median"]:
        gap["level"] = "high_roe"


def profit_ratio(data_dir: Path, symbol: str) -> Decimal | None:
    """Parent profit of the last four consecutive quarters over the average of the last three years (statements, or statements-financial
    for a bank, securities firm or insurer), to 4 places; None when a figure is missing or the average is not positive."""
    root = Path(data_dir)
    record = _json(root / "statements" / f"{symbol}.json") or _json(root / "statements-financial" / f"{symbol}.json") or {}
    quarters, years = record.get("quarters") or {}, record.get("years") or {}
    if not quarters:
        return None
    year, n = (int(x) for x in max(quarters).split("-Q"))
    keys = [f"{(year * 4 + n - 1 - b) // 4}-Q{(year * 4 + n - 1 - b) % 4 + 1}" for b in range(4)]
    recent = [_num((quarters.get(k) or {}).get("npat_parent")) for k in keys]
    past = [_num((years.get(y) or {}).get("npat_parent")) for y in sorted(y for y in years if y.isdigit())[-3:]]
    if None in recent or len(past) < 3 or None in past or sum(past) <= 0:
        return None
    return (sum(recent) / (sum(past) / 3)).quantize(Decimal("0.0001"))


def peer_multiples(peers: list[str], multiples: dict, *, group: str | None, own: str | None = None,
                   profit_ratio: Decimal | None = None) -> dict:
    """The peers' positive P/E and P/B with outliers left out, how many were, the group's name and the multiples' date; with `own`,
    that ticker's multiples against the peers' fences (gap_pe, gap_pb)."""
    out = {"group": group, "date": None}
    for key in ("pe", "pb"):
        values = [v for v in (_num((multiples.get(s) or {}).get(key)) for s in peers) if v is not None and v > 0]
        out[key], out[f"removed_{key}"] = tukey(values)
        out[f"spread_{key}"] = spread(values)
        if own is not None:
            out[f"gap_{key}"] = multiple_gap(_num((multiples.get(own) or {}).get(key)), values, out[key], "P/E" if key == "pe" else "P/B")
    if own is not None and out["gap_pe"]["level"] == "high" and profit_ratio is not None:
        out["gap_pe"]["profit_ratio"] = profit_ratio
        if profit_ratio < PROFIT_DROP:  # P/E high because its denominator sank, not because the price is (owner, 16/12/2026)
            out["gap_pe"]["level"] = "high_drop"
    if own is not None and out["gap_pb"]["level"] == "high" and out["gap_pe"]["level"] in ("within", "low"):
        _explain_by_roe(out["gap_pb"], out["gap_pe"]["own"], peers, multiples)
    dates = [m.get("date") for s in peers if (m := multiples.get(s)) and m.get("date")]
    out["date"] = max(dates) if dates else None
    return out


def market_peers(data_dir: Path, symbol: str) -> dict | None:
    """peer_multiples for a ticker's So sánh ngành group from the stored market multiples; None without a group."""
    root = Path(data_dir)
    found = _group(root, symbol, None)
    if "thieu" in found:
        return None
    level = found["level"]
    name = f"{found['sector']} (ICB cấp {level})"
    return peer_multiples(found["peers"], BetaStore(root).read().get("multiples") or {}, group=name, own=symbol,
                          profit_ratio=profit_ratio(root, symbol))


def _text(v) -> str | None:
    return None if v is None else format(Decimal(v).normalize(), "f")


def reference_multiples(data_dir: Path, symbol: str) -> dict:
    """Định giá công ty (CGBA bài 4.1) for Claude: the peers' median P/E and P/B as on Định giá tham khảo, and the ticker's EV/EBITDA history."""
    from .statements import StatementStore
    from investment_agent.valuation.statement_table import ev_ebitda_history
    root = Path(data_dir)
    found = _group(root, symbol, None)
    if "thieu" in found:
        peer = {"nhom": None, "ngay": None, "pe": None, "pb": None, "reason": found["ly_do"]}
    else:
        got = peer_multiples(found["peers"], BetaStore(root).read().get("multiples") or {}, group=f"{found['sector']} (ICB cấp {found['level']})",
                             own=symbol, profit_ratio=profit_ratio(root, symbol))
        levels = {"high": "cao bất thường", "low": "thấp bất thường", "within": "trong khoảng ngành",
                  "high_roe": "cao hơn rào nhưng vì ROE cao hơn ngành (P/E trong khoảng)",
                  "high_drop": "cao hơn rào vì lợi nhuận 4 quý dưới một nửa bình quân 3 năm"}
        peer = {"nhom": got["group"], "ngay": got["date"], "reason": None,
                "lech_nganh": {k: {"cua_ma": _text(g["own"]), "rao_duoi": _text(g["low"]), "rao_tren": _text(g["high"]),
                                   "muc": levels.get(g["level"]), "reason": g["reason"],
                                   "roe_ngam_dinh": _text(g["roe"]), "roe_trung_vi_nhom": _text(g["roe_median"]),
                                   "q3_q1": _text(g["spread"]), "phan_tan_rong": g["dispersed"],
                                   "loi_nhuan_4_quy_so_binh_quan_3_nam": _text(g["profit_ratio"])} for k in ("pe", "pb") if (g := got[f"gap_{k}"])}}
        for key in ("pe", "pb"):
            values = got[key]
            peer[key] = {"trung_vi": _text(median(values)), "so_ma": len(values), "bo_outlier": got[f"removed_{key}"]} if values else None
        if peer["pe"] is None and peer["pb"] is None:
            peer["reason"] = "Chưa có P/E, P/B VNDirect của mã cùng nhóm (beta-sync chạy ở lượt 20:00)"
    ev = ev_ebitda_history(StatementStore(root / "statements").read(symbol))
    history = {"trung_vi": _text(ev["median"]), "so_quy": ev["quarters"], "hien_tai": _text(ev["now"]), "quy": ev["quarter"],
               "ebitda_4_quy": _text(ev["ebitda_ttm"]), "no_rong": _text(ev["net_debt"]), "co_dong_khong_kiem_soat": _text(ev["minority"]),
               "reason": ev["reason"]}
    return {"cung_nganh": peer, "ev_ebitda_lich_su": history}
