import { describe, expect, it } from "vitest";
import { leanText } from "./stock-groups";

const zero = { profit_growth: "0.0000", sales_growth: "0.0000", efficiency: "0.0000", cyclical: "0.0000", defensive: "0.0000", mature: "0.0000", recovery: "0.0000" };

describe("nhóm cổ phiếu đang nắm", () => {
  it("names the largest kind and says when nothing is defensive", () => {
    expect(leanText({ groups: { ...zero, cyclical: "0.6000", sales_growth: "0.3000" }, none: "0.1000", unread: [], unpriced: [] })).toBe("Cổ phiếu bạn đang nắm nghiêng nhiều nhất về nhóm chu kỳ và ngân hàng: 60,0%; chưa có mã nào thuộc nhóm phòng thủ.");
    expect(leanText({ groups: { ...zero, defensive: "0.6000" }, none: "0.4000", unread: [], unpriced: [] })).toBe("Cổ phiếu bạn đang nắm nghiêng nhiều nhất về nhóm phòng thủ: 60,0%.");
    expect(leanText({ groups: zero, none: "1.0000", unread: [], unpriced: [] })).toBe("Cổ phiếu bạn đang nắm chưa rơi vào nhóm nào.");
    expect(leanText(null)).toBeNull();
  });
});
