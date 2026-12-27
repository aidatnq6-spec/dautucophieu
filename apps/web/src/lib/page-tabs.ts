/** Pages split into tabs (a ticker's page, Danh mục, Vĩ mô): which block sits in which tab and in what order, and the tab a hash names.
 * The first tab is the default; "Tất cả" comes last and keeps the page's own order. */
export const ALL = "tat-ca";

export type TabSet = {
  tabs: readonly (readonly [string, string])[];
  blocks: Readonly<Record<string, readonly string[]>>;
  /** Blocks named by their own id in links from other pages, and the tab that holds them (known before the block is drawn). */
  sections?: Readonly<Record<string, string>>;
};

export function placeOf(set: TabSet, block: string): { tab: string; order: number } {
  for (const [tab, blocks] of Object.entries(set.blocks)) {
    const order = blocks.indexOf(block);
    if (order >= 0) return { tab, order };
  }
  throw new Error(`no tab for ${block}`);
}

export const isTab = (set: TabSet, id: string) => set.tabs.some(([t]) => t === id);

/** The tab to open for a hash: a tab's name opens it; a block's id opens the tab holding it (Tất cả, when open, stays open);
 * anything else opens the first tab. `holder` finds the tab of an element on the page by its id. */
export function tabFromHash(set: TabSet, hash: string, holder?: (id: string) => string | null, current?: string): string {
  const first = set.tabs[0][0];
  let id = hash.replace(/^#/, "");
  try { id = decodeURIComponent(id); } catch { return first; }
  if (isTab(set, id)) return id;
  const tab = set.sections?.[id] ?? holder?.(id) ?? null;
  if (!tab) return first;
  return current === ALL ? ALL : tab;
}

/** A block is drawn (and loads its numbers) only while its tab or Tất cả is open, so opening the page asks only for the open tab's
 * numbers. A block that loads nothing of its own (`eager`) is always drawn, so a link to something inside it finds it. */
export function rendersPart(open: string, tab: string, eager = false): boolean {
  return eager || open === ALL || open === tab;
}

/** Tabs shown in the bar: those with a block on the page, the open one, and Tất cả. */
export function shownTabs(set: TabSet, filled: ReadonlySet<string>, open: string): string[] {
  return set.tabs.map(([id]) => id).filter((id) => id === ALL || id === open || filled.has(id));
}
