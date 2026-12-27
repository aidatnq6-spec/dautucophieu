/** The tabs of a ticker's page (/research/<MÃ>), which block sits in which tab and in what order, and the tab a hash names
 * (spec docs/superpowers/specs/2026-12-22-tab-trang-ma-design.md). */
import * as page from "./page-tabs";

export const ALL = page.ALL;

export const TABS = [["tong-quan", "Tổng quan"], ["tai-chinh", "Tài chính"], ["rui-ro", "Thuyết minh & rủi ro"], ["nganh", "Ngành"],
  ["dinh-gia", "Định giá"], ["co-dong", "Cổ đông & sự kiện"], ["tai-lieu", "Tài liệu & AI"], [ALL, "Tất cả"]] as const;

export type TabId = (typeof TABS)[number][0];

export const TAB_BLOCKS = {
  "tong-quan": ["thesis-nav", "reference-valuation", "thesis-model"],
  "tai-chinh": ["tables", "profit-bridge", "balance-summary", "segments", "operating", "bank", "projects", "fixed-assets"],
  "rui-ro": ["quality", "early-lights", "balance-watch", "related-receivables", "indirect-notes", "commitments"],
  "nganh": ["peers", "five-forces", "sector-views"],
  "dinh-gia": ["capital", "forward-valuation", "assumptions", "report-reaction", "dividends"],
  "co-dong": ["people", "insider", "esop", "funds", "events"],
  "tai-lieu": ["doc-ask", "evidence"],
} as const satisfies Record<Exclude<TabId, typeof ALL>, readonly string[]>;

export type Block = (typeof TAB_BLOCKS)[keyof typeof TAB_BLOCKS][number];

/** Blocks named by their own id in links from other pages, and the tab that holds them. */
const SECTION_TAB: Record<string, TabId> = { "so-sanh-cung-nganh": "nganh", "kich-ban-chi-bao": "tong-quan" };

export const STOCK_TABS = { tabs: TABS, blocks: TAB_BLOCKS, sections: SECTION_TAB } as const satisfies page.TabSet;

export const placeOf = (block: Block) => page.placeOf(STOCK_TABS, block) as { tab: TabId; order: number };
export const tabFromHash = (hash: string, holder?: (id: string) => TabId | null, current?: TabId) => page.tabFromHash(STOCK_TABS, hash, holder, current) as TabId;
export const rendersPart: (open: TabId, tab: TabId, eager?: boolean) => boolean = page.rendersPart;
export const shownTabs = (filled: ReadonlySet<string>, open: TabId) => page.shownTabs(STOCK_TABS, filled, open) as TabId[];
