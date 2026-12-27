import { describe, expect, it } from "vitest";
import { type ViewResult, resultText, toldText } from "./view-results";

describe("Các Nhận định và giá sau đó", () => {
  it("tells what the price did beside VN-Index, only for sessions that have passed", () => {
    const now = { to: "2026-12-25", change: 0.031, excess: -0.012 };
    const r: ViewResult = { status: "ok", passed: 27, after: { "20": { to: "2026-12-16", change: -0.05, excess: null }, "60": null }, now };
    expect(resultText(r)).toBe("Từ đó tới nay: sau 20 phiên giá −5,0%, thiếu VN-Index phiên đó; đến 25/12/2026 (27 phiên) giá +3,1%, hơn kém VN-Index −1,2%.");
    expect(resultText({ ...r, passed: 0, now: null })).toBe("Từ đó tới nay: chưa có phiên mới.");
    expect(resultText({ status: "no_start" })).toContain("chưa có giá đã lưu");
  });
  it("keeps the middle back until ten results", () => {
    expect([toldText({ n: 0, median: null, beat: null }), toldText({ n: 4, median: null, beat: null }), toldText({ n: 12, median: -0.02, beat: 4 })])
      .toEqual(["chưa có", "4 nhận định, chưa đủ 10 để nói", "−2,0%; hơn VN-Index 4 trong 12 lần"]);
  });
});
