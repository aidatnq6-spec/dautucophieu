import { ALL, type TabSet } from "./page-tabs";

/** The tabs of Thống kê lịch sử (spec docs/superpowers/specs/2026-11-21-thong-ke-lich-su-design.md, phần Chia tab). */
export const HISTORY_TABS = {
  tabs: [["mua-luc-nay", "Mua lúc này"], ["vi-mo", "Vĩ mô & cú sốc"], ["chu-ky", "Chu kỳ VN-Index"], ["cach-mua", "Cách mua"], ["kiem-chung", "Kiểm chứng quy tắc"], [ALL, "Tất cả"]],
  blocks: {
    "mua-luc-nay": ["pe", "cheap", "yearlow", "deepstocks"],
    "vi-mo": ["shocks", "states", "lights"],
    "chu-ky": ["cycles", "crosses", "delay", "stretch"],
    "cach-mua": ["buying"],
    "kiem-chung": ["rules"],
  },
} as const satisfies TabSet;

/** The tabs with a block that looks a chosen number of sessions ahead. */
export const HORIZON_TABS = ["mua-luc-nay", "vi-mo"] as const;
