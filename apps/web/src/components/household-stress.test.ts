import { describe, expect, it } from "vitest";
import { coverText, layerChanges, readShock, type Layer } from "./household-stress";

const layer = (over: Partial<Layer>): Layer => ({ id: "stocks", before: "350", after: "280", share_before: "0.3500", share_after: "0.3000", target_min: "0.30", target_max: "0.35",
  status_before: "ok", status_after: "short", gap_after: "20", ...over });

describe("Thử sức chịu đựng cả nhà", () => {
  it("reads signs and commas, and leaves a blank as no change", () => {
    expect(readShock({ market: "−20", gold: "5,5", crypto: "", property: " ", income: "-100", rate_add: "2" }, true))
      .toEqual({ ok: { market: "-20", gold: "5.5", crypto: null, property: null, income: "-100", rate_add: "2", loans_apart: true } });
  });
  it("names the field it cannot read or that is out of range", () => {
    expect(readShock({ market: "abc" }, false)).toEqual({ error: "VN-Index: nhập số phần trăm từ −100, ví dụ −20, hoặc để trống." });
    expect(readShock({ income: "-120" }, false)).toEqual({ error: "Thu nhập: nhập số phần trăm từ −100, ví dụ −20, hoặc để trống." });
    expect(readShock({ rate_add: "-1" }, false)).toEqual({ error: "Lãi vay: nhập số điểm phần trăm cộng thêm từ 0 đến 30, hoặc để trống." });
  });
  it("says how long the money at hand lasts", () => {
    expect(coverText({ state: "runs_out", months: 5 })).toBe("đủ 5 tháng");
    expect(coverText({ state: "runs_out", months: 0 })).toBe("không đủ một tháng");
    expect(coverText({ state: "no_need", months: null })).toBe("không phải dùng tới");
    expect(coverText({ state: "lasts", months: null })).toBe("đủ ít nhất 10 năm");
    expect(coverText(null)).toBe("chưa tính được: chưa có Sổ tài sản");
  });
  it("lists only the layers whose place against the target moved", () => {
    expect(layerChanges([layer({}), layer({ id: "gold", status_after: "ok", gap_after: null })])).toEqual(["Cổ phiếu: từ trong khung thành thiếu 20 đ"]);
  });
});
