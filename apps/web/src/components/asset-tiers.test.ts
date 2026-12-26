import { describe, expect, it } from "vitest";
import { barWidths, verdictText, type TiersView } from "./asset-tiers";

const v = (over: Partial<TiersView>): TiersView => ({ status: "ok", tiers: [{ tier: 5, total: "100", share: "0.1", parts: [] }, { tier: 4, total: "300", share: "0.3", parts: [] },
  { tier: 3, total: "200", share: "0.2", parts: [] }, { tier: 2, total: "1100", share: "0.4", parts: [{ id: "home", amount: "1000" }] }],
  total: "1700", home: "1000", above: "400", below: "300", inverted: true, reason: null, missing: [], vn30_date: null, bonds_whole: false, ...over });

describe("Tháp 5 tầng", () => {
  it("says which side is heavier, the home left out", () => {
    expect(verdictText(v({}))).toBe("Tháp đang lộn ngược: tầng 4 và 5 (400 đ) nặng hơn tầng 2 và 3 (300 đ), không tính nhà để ở.");
    expect(verdictText(v({ above: "200", inverted: false }))).toBe("Tháp đứng vững: tầng 2 và 3 (300 đ) không nhẹ hơn tầng 4 và 5 (200 đ), không tính nhà để ở.");
  });
  it("withholds the verdict and says why", () => {
    expect(verdictText(v({ inverted: null, reason: "missing", missing: ["Đất A", "XYZ"] }))).toBe("Chưa kết luận được: chưa có giá trị hoặc chưa biết xếp tầng nào cho Đất A, XYZ.");
    expect(verdictText(v({ inverted: null, reason: "no_property_book" }))).toContain("chưa lưu sổ nhà đất và khoản vay");
  });
  it("draws each tier against the widest, without the home", () => {
    expect(barWidths(v({}))).toEqual({ 5: 33, 4: 100, 3: 67, 2: 33 });
    expect(barWidths(v({ tiers: [{ tier: 5, total: "0", share: null, parts: [] }] }))).toEqual({ 5: 0 });
  });
});
