import { describe, expect, it } from "vitest";
import { changesText, flatText } from "./flat-board";

describe("Mã đang đi ngang", () => {
  it("tells the state with the change, what was kept and the changes of side", () => {
    expect(flatText({ flat: true, kept: -0.043, change: -0.021, low: 95, high: 108, sessions: 12, week_changes: 4 }))
      .toBe("Đang đi ngang: 60 phiên qua giá đổi −2,1%, giữ được 4,3% quãng đường đã đi. Giá đóng cửa tuần đổi bên so với MA10 trong 12 tuần: 4 lần.");
    expect(flatText({ flat: false, kept: 0.3, change: 0.25, low: 95, high: 128, sessions: 0, week_changes: null })).toContain("Không đi ngang: 60 phiên qua giá đổi +25,0%");
    expect([changesText(null), changesText(0), changesText(1)]).toEqual(["chưa đủ tuần", "không lần nào", "1 lần"]);
  });
});
