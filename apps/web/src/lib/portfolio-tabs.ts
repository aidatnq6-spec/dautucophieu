import { ALL, type TabSet } from "./page-tabs";

/** The tabs of Danh mục & Giao dịch (spec docs/superpowers/specs/2026-12-27-tab-danh-muc-vi-mo-design.md). */
export const PORTFOLIO_TABS = {
  tabs: [["tong-quan", "Tổng quan"], ["hieu-qua", "Hiệu quả"], ["co-cau", "Cơ cấu & rủi ro"], ["ke-hoach", "Luận điểm & kế hoạch"],
    ["giao-dich", "Giao dịch & cổ tức"], [ALL, "Tất cả"]],
  blocks: {
    "tong-quan": ["summary", "holdings", "asset-map"],
    "hieu-qua": ["performance", "daily-calendar", "month-bridge", "return-hurdle", "held-charts"],
    "co-cau": ["concentration", "links", "stock-turns", "fall-watch", "stress"],
    "ke-hoach": ["theses", "buy-plan", "drawdown", "giveback", "baskets"],
    "giao-dich": ["ledger", "corporate"],
  },
} as const satisfies TabSet;
