import { describe, expect, it } from "vitest";
import { chartHref, pickFrom } from "./chart-pick";
import { tabFromHash } from "./page-tabs";
import { TREND_TABS } from "./trend-tabs";

describe("the address of a ticker's chart", () => {
  it("opens the tab that holds the chart, on the ticker and the frame asked for", () => {
    const url = new URL(chartHref("FPT", "1W"), "http://x");
    expect([url.pathname, tabFromHash(TREND_TABS, url.hash)]).toEqual(["/trend", "tra-ma"]);
    expect(pickFrom(url.search)).toEqual({ symbol: "FPT", interval: "1W" });
    expect(pickFrom(new URL(chartHref("HPG"), "http://x").search)).toEqual({ symbol: "HPG", interval: "1D" });
    expect(pickFrom(new URL(chartHref("HPG", "1H"), "http://x").search)).toEqual({ symbol: "HPG", interval: "1H" });
  });
  it("names no ticker for an address without a proper one, and the day for an unknown frame", () => {
    expect(["", "?ma=", "?ma=../x", "?ma=ABCDEFGHIJK"].map(pickFrom)).toEqual([null, null, null, null]);
    expect(pickFrom("?ma=FPT&khung=5p")).toEqual({ symbol: "FPT", interval: "1D" });
  });
});
