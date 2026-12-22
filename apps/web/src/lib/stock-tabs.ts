/** The tabs of a ticker's page (/research/<MÃ>), which block sits in which tab and in what order, and the tab a hash names
 * (spec docs/superpowers/specs/2026-12-22-tab-trang-ma-design.md). */
export const ALL = "tat-ca";

export const TABS = [["tong-quan", "Tổng quan"], ["tai-chinh", "Tài chính"], ["rui-ro", "Thuyết minh & rủi ro"], ["nganh", "Ngành"],
  ["dinh-gia", "Định giá"], ["co-dong", "Cổ đông & sự kiện"], ["tai-lieu", "Tài liệu & AI"], [ALL, "Tất cả"]] as const;

export type TabId = (typeof TABS)[number][0];
const DEFAULT: TabId = "tong-quan";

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

export function placeOf(block: Block): { tab: TabId; order: number } {
  for (const [tab, blocks] of Object.entries(TAB_BLOCKS) as [TabId, readonly Block[]][]) {
    const order = blocks.indexOf(block);
    if (order >= 0) return { tab, order };
  }
  throw new Error(`no tab for ${block}`);
}

const isTab = (id: string): id is TabId => TABS.some(([t]) => t === id);

/** The tab to open for a hash: a tab's name opens it; a block's id opens the tab holding it (Tất cả, when open, stays open);
 * anything else opens Tổng quan. `holder` finds the tab of an element on the page by its id. */
export function tabFromHash(hash: string, holder?: (id: string) => TabId | null, current?: TabId): TabId {
  let id = hash.replace(/^#/, "");
  try { id = decodeURIComponent(id); } catch { return DEFAULT; }
  if (isTab(id)) return id;
  const tab = SECTION_TAB[id] ?? holder?.(id) ?? null;
  if (!tab) return DEFAULT;
  return current === ALL ? ALL : tab;
}

/** A block is drawn (and loads its numbers) only while its tab or Tất cả is open, so opening the page asks only for the open tab's
 * numbers; leaving a tab drops its blocks and opening it again loads them anew. A block that loads nothing of its own (`eager`) is always
 * drawn, so a link to something inside it finds it. */
export function rendersPart(open: TabId, tab: TabId, eager = false): boolean {
  return eager || open === ALL || open === tab;
}

/** Tabs shown in the bar: those with a block on the page, the open one, and Tất cả. */
export function shownTabs(filled: ReadonlySet<string>, open: TabId): TabId[] {
  return TABS.map(([id]) => id).filter((id) => id === ALL || id === open || filled.has(id));
}
