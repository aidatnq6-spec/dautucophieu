import { ALL, type TabSet } from "./page-tabs";

/** The tabs of Mùa báo cáo (spec docs/superpowers/specs/2026-12-27-tien-do-mua-bao-cao-design.md, phần 5). */
export const EARNINGS_TABS = {
  tabs: [["tien-do", "Tiến độ & rà soát"], ["ket-qua", "Kết quả"], ["nganh", "Ngành & dòng tiền"], [ALL, "Tất cả"]],
  blocks: {
    "tien-do": ["progress", "review"],
    "ket-qua": ["results"],
    "nganh": ["sectors", "cash", "associates"],
  },
  sections: { "ra-soat": "tien-do" },
} as const satisfies TabSet;
