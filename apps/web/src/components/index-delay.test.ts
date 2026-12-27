import { describe, expect, it } from "vitest";
import { restText, spreadText, toldText } from "./index-delay";

describe("Độ trễ khi xác nhận đỉnh, đáy", () => {
  it("tells how late and how far, or why there is no date", () => {
    expect(toldText({ state: "ok", on: "2020-11-30", months: 8.2, moved: 0.5216, left: 0.52 })).toBe("8,2 tháng, chỉ số đã +52,2%");
    expect([toldText({ state: "before" }), toldText({ state: "late" }), toldText({ state: "waiting" })]).toEqual(["đã ở phía này từ trước", "chưa kịp báo thì đã đảo chiều", "chưa báo"]);
  });
  it("sums a way up with the turns it missed", () => {
    expect(spreadText({ count: 4, ok: 3, late: 1, before: 0, months: 4.8, moved: -0.1783 })).toBe("chậm 4,8 tháng, đã −17,8%");
    expect(restText({ count: 4, ok: 2, late: 1, before: 1, months: 3.7, moved: -0.2 })).toBe("2/4 lần báo kịp, 1 lần lỡ, 1 lần đã ở phía đó từ trước");
    expect(spreadText({ count: 1, ok: 0, late: 1, before: 0, months: null, moved: null })).toBe("không lần nào báo kịp");
  });
});
