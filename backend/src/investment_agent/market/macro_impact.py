"""Sự kiện vĩ mô → ngành (MAI buổi 5 mục 8, owner 21/12/2026; docs/superpowers/specs/2026-12-21-su-kien-vi-mo-design.md).

The lesson's order "sự kiện vĩ mô X → biến Y → ngành": for each group of macro variables, every value chain one of its series reaches,
at which stage, whether a rise is good or bad for the chain, the factor's weight, and what the series did over its month as Chuỗi giá
trị reads it. Built from the scored chains only; no new source, nothing personal, no ticker.
"""

from investment_agent.market.leading import CUSTOMS_SERIES
from investment_agent.market.value_chain_public import DIRECTION, STAGES, STATUS, WEIGHT, _span_note, _why_missing

# The lesson's variables (owner, 21/12/2026); a series named in no group falls under Khác.
GROUPS = (
    ("lai_suat", "Lãi suất", ("deposit_12m", "vn_interbank_on", "vn10y")),
    ("ty_gia", "Tỷ giá", ("usd_vnd_vcb", "usd_vnd_central", "usd_vnd_sbv", "usd_vnd_free")),
    ("gia_dau", "Giá dầu", ("wti", "brent", "vn_ron95_price")),
    ("cau_trong_nuoc", "Cầu trong nước", ("vn_retail_yoy", "vn_public_invest_yoy", "vn_credit_ytd", "vn_fdi_disbursed_yoy", "vnindex_value")),
    ("xuat_nhap_khau", "Xuất nhập khẩu (Hải quan)", CUSTOMS_SERIES),  # owner, 21/12/2026: its own group, out of Khác
)
OTHER = ("khac", "Hàng hóa, cước và chỉ báo khác")
_RANK = {"major": 0, "minor": 1, "small": 2}
NOTE = ("Mỗi dòng là một yếu tố của một chuỗi giá trị chịu tác động của biến: khâu bị tác động, biến tăng là tốt hay xấu cho chuỗi, "
        "trọng số, và chiều 1 tháng của chỉ báo như Chuỗi giá trị đọc (số xuất nhập khẩu của Hải quan: tổng 3 tháng gần nhất so với "
        "cùng 3 tháng năm trước). Tác động là phép tính trên chiều đó, không phải dự báo; chuỗi "
        "chưa duyệt vẫn được liệt kê, kèm da_duyet. Không nêu mã nào thuộc chuỗi.")


def group_of(indicator: str) -> str:
    return next((gid for gid, _, ids in GROUPS if indicator in ids), OTHER[0])


def macro_impact(chains: list[dict], *, with_reading: bool = False) -> dict:
    """chains as scored_chains gives them. with_reading adds each factor's raw reading and missing reason, for the page."""
    rows: dict[str, list[dict]] = {gid: [] for gid, _, _ in (*GROUPS, (*OTHER, ()))}
    for c in chains:
        for f in c["factors"]:
            if f.get("kind") == "event" or not f.get("indicator"):
                continue
            r = f["reading"]
            row = {"chuoi": c["name"], "nganh": c["icb"], "da_duyet": c["status"] == "approved", "khau": STAGES[f["stage"]],
                   "yeu_to": f["label"], "chi_bao": f.get("indicator_label") or f["indicator"], "ma_chi_bao": f["indicator"],
                   "khi_tang": STATUS[f["when_up"]], "trong_so": WEIGHT[f["weight"]], "chieu": DIRECTION.get(r["direction"]) if r else None,
                   "tac_dong": STATUS[f["status"]], "so_moi_nhat": {"ngay": r["date"], "gia_tri": r["value"]} if r else None,
                   "thay_doi": r.get("change") if r else None, "so_sanh_dai": _span_note(r), "thieu": _why_missing(f["missing"]), "_rank": _RANK[f["weight"]]}
            if with_reading:
                row |= {"reading": r, "missing": f["missing"]}
            rows[group_of(f["indicator"])].append(row)
    groups = []
    for gid, name, ids in (*GROUPS, (*OTHER, ())):
        found = sorted(rows[gid], key=lambda x: (x["_rank"], x["chuoi"]))
        for x in found:
            del x["_rank"]
        count = {k: sum(x["tac_dong"] == k for x in found) for k in ("tot", "xau", "trung_tinh", "chua_danh_gia")}
        groups.append({"id": gid, "ten": name, "chi_bao": list(ids) or sorted({x["ma_chi_bao"] for x in found}), "dong": found, "dem": count})
    return {"nhom": groups, "luu_y": NOTE}
