import { describe, expect, it } from "vitest";
import { ALL, TABS, TAB_BLOCKS, placeOf, rendersPart, shownTabs, tabFromHash } from "./stock-tabs";

describe("stock page tabs", () => {
  it("lists the seven tabs and Tất cả last", () => {
    expect(TABS.map(([id]) => id)).toEqual(["tong-quan", "tai-chinh", "rui-ro", "nganh", "dinh-gia", "co-dong", "tai-lieu", "tat-ca"]);
    expect(TABS.at(-1)).toEqual([ALL, "Tất cả"]);
  });

  it("places every block in exactly one tab, in the order of the spec", () => {
    const all = Object.values(TAB_BLOCKS).flat();
    expect(new Set(all).size).toBe(all.length);
    expect(TAB_BLOCKS["tong-quan"]).toEqual(["thesis-nav", "reference-valuation", "thesis-model"]);
    expect(TAB_BLOCKS["tai-chinh"]).toEqual(["tables", "profit-bridge", "balance-summary", "segments", "operating", "bank", "projects", "fixed-assets"]);
    expect(TAB_BLOCKS["rui-ro"][0]).toBe("quality");
    expect(TAB_BLOCKS["dinh-gia"]).toEqual(["capital", "forward-valuation", "assumptions", "report-reaction", "dividends"]);
    expect(TAB_BLOCKS["nganh"]).toEqual(["peers", "five-forces", "sector-views"]);
    expect(TAB_BLOCKS["tai-lieu"]).toEqual(["doc-ask", "evidence"]);
    expect(placeOf("balance-summary")).toEqual({ tab: "tai-chinh", order: 2 });
    expect(placeOf("evidence")).toEqual({ tab: "tai-lieu", order: 1 });
  });

  it("reads the tab from the hash: a tab name, a block id, or Tổng quan", () => {
    expect(tabFromHash("")).toBe("tong-quan");
    expect(tabFromHash("#tai-chinh")).toBe("tai-chinh");
    expect(tabFromHash("#tat-ca")).toBe("tat-ca");
    expect(tabFromHash("#so-sanh-cung-nganh")).toBe("nganh");
    expect(tabFromHash("#kich-ban-chi-bao")).toBe("tong-quan");
    expect(tabFromHash("#ev-1", (id) => (id === "ev-1" ? "tai-lieu" : null))).toBe("tai-lieu");
    expect(tabFromHash("#la", () => null)).toBe("tong-quan");
    expect(tabFromHash("#%E1%BB%A9")).toBe("tong-quan");
  });

  it("keeps Tất cả open when the hash names a block", () => {
    expect(tabFromHash("#so-sanh-cung-nganh", undefined, "tat-ca")).toBe("tat-ca");
    expect(tabFromHash("#tai-chinh", undefined, "tat-ca")).toBe("tai-chinh");
  });

  it("hides tabs with no block, but never the open one or Tất cả", () => {
    expect(shownTabs(new Set(["tong-quan", "nganh"]), "tong-quan")).toEqual(["tong-quan", "nganh", "tat-ca"]);
    expect(shownTabs(new Set(["tong-quan"]), "rui-ro")).toEqual(["tong-quan", "rui-ro", "tat-ca"]);
  });

  it("draws a block only while its tab or Tất cả is open, unless it loads nothing of its own", () => {
    expect(rendersPart("tai-chinh", "tai-chinh")).toBe(true);
    expect(rendersPart("tong-quan", "tai-chinh")).toBe(false);
    expect(rendersPart(ALL, "tai-chinh")).toBe(true);
    expect(rendersPart("tong-quan", "tai-lieu", true)).toBe(true);
  });
});
