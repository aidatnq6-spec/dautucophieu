import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { BreakEven, GoldChart, changeText, inWindow, segments, type Day } from "./gold-prices";

const days: Day[] = [["2026-11-01", "11000000", null], ["2026-12-20", "11500000", "11620000"], ["2026-12-22", "11600000", "11720000"], ["2026-12-29", "11680000", "11800000"]];

describe("the gold chart", () => {
  it("counts the window back from the last day kept", () => {
    expect(inWindow(days, 7).map((d) => d[0])).toEqual(["2026-12-22", "2026-12-29"]);
    expect(inWindow(days, null)).toHaveLength(4);
  });
  it("breaks the line where more than a week was not read or there is no price, rather than drawing through it", () => {
    expect(segments(days, 1).map((s) => s.length)).toEqual([1, 3]);
    expect(segments(days, 2).map((s) => s.length)).toEqual([3]);
  });
  it("draws both lines with a readable name, and says when one day is all there is", () => {
    const html = renderToStaticMarkup(<GoldChart days={days} />);
    expect(html).toContain("Giá mua vào và bán ra từ 01/11/2026 đến 29/12/2026");
    expect(html.match(/<path/g)).toHaveLength(2);
    expect(html).toContain('viewBox="0 0 640 220"');  // drawn at the width it is given, so its words keep their size on a phone
    expect(renderToStaticMarkup(<GoldChart days={days.slice(-1)} />)).toContain("Mới có một ngày");
  });
  it("tells how often holding that long had paid the spread back, and when the evidence is thin", () => {
    const html = renderToStaticMarkup(<BreakEven since="2025-02-08" waits={[{ days: 30, bought: 200, recovered: 98, apart: 22, median: "-0.003" }, { days: 365, bought: 0, recovered: 0, apart: 0, median: null }]} />);
    expect(html).toContain("49%");
    expect(html).toContain("0 (rất ít)");
    expect(html.match(/—/g)).toHaveLength(2);
  });
  it("tells the change with the day it is compared with", () => {
    expect(changeText({ date: "2026-12-28", buy: "-20000" })).toBe("−20.000 đ so với 28/12/2026");
    expect(changeText({ date: "2026-12-28", buy: "0" })).toBe("không đổi so với 28/12/2026");
    expect(changeText(null)).toBe("chưa có ngày trước để so");
  });
});
