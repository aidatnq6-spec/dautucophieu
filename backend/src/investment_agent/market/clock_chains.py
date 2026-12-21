"""Đồng hồ đầu tư → Chuỗi giá trị (Chu kỳ ngành bước 4, owner 21/12/2026; docs/superpowers/specs/2026-12-21-dong-ho-chuoi-gia-tri-design.md).

For each phase, the lesson's sectors with the years they beat the market in that phase and every value chain of the sector with its
current reading, joined by ICB level-2 name. A cross-check of the lesson against today's figures: no forecast, no allocation, no ticker.
"""

from investment_agent.domain.investment_clock import PHASES
from investment_agent.market.value_chain_public import LABELS, STATUS

NOTE = ("Ngành theo pha là của bài học; số năm hơn thị trường như bảng Đồng hồ đầu tư. Mỗi chuỗi giá trị của ngành kèm tỷ trọng tác động "
        "hiện tại theo chiều 1 tháng (như trang Chuỗi giá trị) và các yếu tố đang tốt, đang xấu; nhận định tổng chỉ có ở chuỗi đã duyệt. "
        "Đây là đối chiếu, không phải dự báo hay gợi ý tỷ trọng.")


def clock_chains(clock_out: dict, chains: list[dict]) -> dict:
    """clock_out: investment_clock.clock(); chains: value_chain_scores.scored_chains()."""
    now = clock_out.get("hien_tai") or {}
    default = now.get("pha") or now.get("nghieng")
    history = {s["nganh"]: s["pha"] for s in clock_out.get("nganh") or []}

    def chain(c: dict) -> dict:
        named = lambda status: [f["label"] for f in c["factors"] if f["status"] == status]  # noqa: E731
        return {"ten": c["name"], "da_duyet": c["status"] == "approved", "nhan": LABELS.get(c.get("label")),
                "ty_trong": {STATUS[k]: v for k, v in c["score"].items()}, "dang_tot": named("good"), "dang_xau": named("bad")}

    phases = {}
    for phase, lesson in PHASES.items():
        rows = []
        for sector in lesson["nganh"]:
            cell = (history.get(sector) or {}).get(phase)
            rows.append({"nganh": sector, "hon": cell["hon"] if cell else None, "so_nam": cell["so_nam"] if cell else None,
                         "chuoi": [chain(c) for c in chains if c["icb"] == sector]})
        phases[phase] = rows
    return {"pha_mac_dinh": default, "ro": (now.get("pha") is not None) if default else None, "pha": phases, "luu_y": NOTE}
