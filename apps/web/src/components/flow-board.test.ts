import { describe, expect, it } from "vitest";
import { changeText, leftOut, type ChainReturn } from "./chain-returns";
import { foreignText, foreignWindowText, moneyText, yearPosition, type FlowRow } from "./flow-board";

const row = (over: Partial<FlowRow>): FlowRow => ({ symbol: "AAA", held: false, date: "2026-11-20", close: "11000", pct: "0.01", volume: 1, volume_ratio: "1.00",
  range_position: "0.5", foreign_net_bn: null, foreign_run: null, high_52w: null, low_52w: null, ma20: null, ma50: null, flags: [], missing: [], ...over });

describe("Dòng tiền & kỹ thuật", () => {
  it("writes the foreign net with its run", () => {
    expect(foreignText(row({ foreign_net_bn: "1.5", foreign_run: 6 }))).toBe("+1,5 tỷ · gom 6 phiên");
    expect(foreignText(row({ foreign_net_bn: "-0.25", foreign_run: -2 }))).toBe("−0,3 tỷ · xả 2 phiên");
    expect(foreignText(row({}))).toBe("—");
  });

  it("adds the share of the foreign net selling when it is focused on the ticker (CGBA buổi 3, 15/12/2026)", () => {
    expect(foreignText(row({ foreign_net_bn: "-120", foreign_run: -3, foreign_sell_share: "0.326", flags: ["foreign_sell_focus"] })))
      .toBe("−120,0 tỷ · xả 3 phiên · 32,6% bán ròng 20 phiên");
    expect(foreignText(row({ foreign_net_bn: "-1", foreign_run: -1, foreign_sell_share: "0.02" }))).toBe("−1,0 tỷ · xả 1 phiên");
    expect(foreignWindowText({ from: "2026-11-13", to: "2026-12-14", sessions: 20, total_sell_bn: "16420.4" }))
      .toBe("Khối ngoại xả tập trung: 20 phiên 13/11–14/12/2026, khối ngoại bán ròng tổng 16.420,4 tỷ ở các mã bị bán ròng; tỷ trọng của một mã từ 10% là tập trung.");
    expect(foreignWindowText(null)).toBe("Khối ngoại xả tập trung: chưa đủ 20 phiên khối ngoại trong kho.");
  });

  it("sets the matched value beside the ticker's usual share of HOSE", () => {
    expect(moneyText(row({ value_bn: "368.6", value_share: "0.0404", usual_share: "0.0234" }))).toBe("368,6 tỷ · 4,0% HOSE (thường 2,3%)");
    expect(moneyText(row({ value_bn: "5.2", value_share: "0.0006", usual_share: null }))).toBe("5,2 tỷ · 0,06% HOSE (chưa đủ 20 phiên để so)");
    expect(moneyText(row({}))).toBe("—");
  });

  it("places the close between the 52-week low and high, or says nothing without a year", () => {
    expect(yearPosition(row({ close: "15000", low_52w: "10000", high_52w: "20000" }))).toBe(0.5);
    expect(yearPosition(row({}))).toBeNull();
  });
});

describe("Hiệu suất theo kỳ", () => {
  it("writes a change with one decimal, or a dash when no member has it", () => {
    expect(changeText({ change: "0.0523", n: 3 })).toBe("+5,2%");
    expect(changeText({ change: "-0.1", n: 3 })).toBe("−10,0%");
    expect(changeText({ change: null, n: 0 })).toBe("—");
  });

  it("names the members left out and why", () => {
    const c = { no_data: ["ZZZ"], stale: ["OLD"] } as unknown as ChainReturn;
    expect(leftOut(c)).toBe("chưa có giá: ZZZ · giá cũ: OLD");
    expect(leftOut({ no_data: [], stale: [] } as unknown as ChainReturn)).toBeNull();
  });
});
