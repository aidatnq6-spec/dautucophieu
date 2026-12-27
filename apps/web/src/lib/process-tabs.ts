import { ALL, type TabSet } from "./page-tabs";

/** The tabs of Quy trình danh mục (spec docs/superpowers/specs/2026-12-27-tab-danh-muc-vi-mo-design.md). */
export const PROCESS_TABS = {
  tabs: [["chien-luoc", "8 bước & chiến lược"], ["ket-qua", "Kết quả của tôi"], ["de-yen", "So với để yên"], ["mau", "Chiến lược & danh mục mẫu"], [ALL, "Tất cả"]],
  blocks: {
    "chien-luoc": ["steps", "strategy"],
    "ket-qua": ["sources", "sideways"],
    "de-yen": ["floor"],
    "mau": ["styles", "models"],
  },
} as const satisfies TabSet;
