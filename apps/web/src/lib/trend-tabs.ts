import { ALL, type TabSet } from "./page-tabs";

/** The tabs of Xu hướng (spec docs/superpowers/specs/2026-12-28-bo-cuc-xu-huong-design.md): what was measured with a clear result comes first. */
export const TREND_TABS = {
  tabs: [["da-do", "Đã đo được"], ["tra-ma", "Tra một mã"], ["tham-khao", "Tham khảo"], [ALL, "Tất cả"]],
  blocks: {
    "da-do": ["rules", "breaks", "flat", "macd-pairs", "waves", "retests"],
    "tra-ma": ["board", "steps"],
    "tham-khao": ["week", "frames", "channels", "seasons"],
  },
  sections: { "bieu-do": "tra-ma" },
} as const satisfies TabSet;
