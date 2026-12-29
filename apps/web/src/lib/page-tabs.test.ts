import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { ALL, isTab, placeOf, tabFromHash } from "./page-tabs";
import { ANCHORS } from "../components/macro-summary";
import { EARNINGS_TABS } from "./earnings-tabs";
import { HISTORY_TABS } from "./history-tabs";
import { MACRO_TABS } from "./macro-tabs";
import { PORTFOLIO_TABS } from "./portfolio-tabs";
import { PROCESS_TABS } from "./process-tabs";
import { TREND_TABS } from "./trend-tabs";

const files = (dir: string): string[] => readdirSync(dir).flatMap((f) => { const p = join(dir, f); return statSync(p).isDirectory() ? files(p) : /\.tsx?$/.test(f) ? [p] : []; });

it("every row of Bảng tóm tắt vĩ mô leads to the tab holding its block, before that block is drawn", () => {
  const page = readFileSync("src/app/(private)/macro/page.tsx", "utf8");
  for (const id of new Set(Object.values(ANCHORS))) {
    const source = files("src/components").find((f) => readFileSync(f, "utf8").includes(`id="${id}"`))!;
    const name = /export function (\w+)/.exec(readFileSync(source, "utf8").split(`id="${id}"`)[0].split("\n").filter((l) => l.startsWith("export function")).at(-1)!)![1];
    const block = new RegExp(`block="([^"]+)"><${name}\\b`).exec(page)![1];
    expect([id, tabFromHash(MACRO_TABS, `#${id}`)]).toEqual([id, placeOf(MACRO_TABS, block).tab]);
  }
});

describe.each([["/portfolio", PORTFOLIO_TABS, "src/components/portfolio-view.tsx"], ["/macro", MACRO_TABS, "src/app/(private)/macro/page.tsx"],
  ["/earnings", EARNINGS_TABS, "src/components/earnings-view.tsx"], ["/process", PROCESS_TABS, "src/components/portfolio-process.tsx"],
  ["/trend", TREND_TABS, "src/app/(private)/trend/page.tsx"], ["/history", HISTORY_TABS, "src/components/history-view.tsx"]] as const)("the tabs of %s", (path, set, page) => {
  it("put every block of the page in exactly one tab, and Tất cả last", () => {
    const placed = Object.values(set.blocks).flat() as string[];
    const drawn = [...readFileSync(page, "utf8").matchAll(/<TabPart block="([^"]+)"/g)].map((m) => m[1]);
    expect([...drawn].sort()).toEqual([...placed].sort());
    expect(new Set(placed).size).toBe(placed.length);
    expect(set.tabs.map(([id]) => id)).toEqual([...Object.keys(set.blocks), ALL]);
    expect(placeOf(set, placed[0])).toEqual({ tab: set.tabs[0][0], order: 0 });
  });

  it("are opened by every link of the application that names one", () => {
    const sources = [...files("src"), ...["services", "domain"].flatMap((d) => readdirSync(`../../backend/src/investment_agent/${d}`).filter((f) => f.endsWith(".py"))
      .map((f) => `../../backend/src/investment_agent/${d}/${f}`))].filter((f) => !f.includes(".test."));
    const hashes = sources.flatMap((f) => [...readFileSync(f, "utf8").matchAll(new RegExp(`"${path}#([a-z-]+)"`, "g"))].map((m) => m[1]));
    if (path !== "/history") expect(hashes.length).toBeGreaterThan(0);  // Thống kê lịch sử is linked as a whole page only
    const sections = (set as { sections?: Record<string, string> }).sections ?? {};
    expect(hashes.filter((h) => !isTab(set, h) && !(h in sections))).toEqual([]);
  });

  it("open the first tab for no hash or an unknown one", () => {
    expect(tabFromHash(set, "")).toBe(set.tabs[0][0]);
    expect(tabFromHash(set, "#khong-co")).toBe(set.tabs[0][0]);
    expect(tabFromHash(set, `#${ALL}`)).toBe(ALL);
  });
});
