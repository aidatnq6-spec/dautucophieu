import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { ALL, isTab, placeOf, tabFromHash } from "./page-tabs";
import { PORTFOLIO_TABS } from "./portfolio-tabs";

const files = (dir: string): string[] => readdirSync(dir).flatMap((f) => { const p = join(dir, f); return statSync(p).isDirectory() ? files(p) : /\.tsx?$/.test(f) ? [p] : []; });

describe.each([["/portfolio", PORTFOLIO_TABS, "src/components/portfolio-view.tsx"]] as const)("the tabs of %s", (path, set, page) => {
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
    expect(hashes.length).toBeGreaterThan(0);
    const sections = (set as { sections?: Record<string, string> }).sections ?? {};
    expect(hashes.filter((h) => !isTab(set, h) && !(h in sections))).toEqual([]);
  });

  it("open the first tab for no hash or an unknown one", () => {
    expect(tabFromHash(set, "")).toBe("tong-quan");
    expect(tabFromHash(set, "#khong-co")).toBe("tong-quan");
    expect(tabFromHash(set, `#${ALL}`)).toBe(ALL);
  });
});
