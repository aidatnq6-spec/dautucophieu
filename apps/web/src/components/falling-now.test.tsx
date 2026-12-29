import { describe, expect, it } from "vitest";
import { type Falling, confirmText, fallingMeasured, fallingSummary, fallingText } from "./falling-now";

const fall = (over: Partial<Falling> = {}): Falling => ({ start: { t: "2026-09-01", price: 50 }, top: { t: "2026-10-01", price: 70 }, low: { t: "2026-10-12", price: 60 }, given: 0.5, sessions: 25, rose: 20, confirm: "66.00", gone: false, below200: false, record: null, ...over });
const gone = fall({ gone: true, given: 1.05, low: { t: "2026-10-12", price: 49 } });

describe("Nhịp đang lùi (Elliott, Bài 06)", () => {
  it("tells the depth and the length against the rise before", () => {
    expect(fallingText(fall())).toBe("Đang lùi từ đỉnh 70,00 (01/10/2026): thấp nhất 60,00 (12/10/2026), đã lùi 50% nhịp tăng trước (vừa), kéo dài 25 phiên so với 20 phiên tăng.");
    expect(fallingSummary(fall())).toBe("đang lùi 50% nhịp tăng trước");
  });
  it("calls it no correction once the whole rise is given back", () => {
    expect(fallingText(gone)).toBe("Đang lùi từ đỉnh 70,00 (01/10/2026): thấp nhất 49,00 (12/10/2026), đã mất hết nhịp tăng từ 50,00 (01/09/2026); theo bài không còn là nhịp chỉnh của nhịp tăng đó.");
    expect(fallingSummary(gone)).toBe("đã lùi hết nhịp tăng trước");
  });
  it("names the close that would make the low known", () => {
    expect(confirmText(fall())).toBe("Đóng cửa từ 66,00 (cao hơn đáy này 10%) thì đáy được xác nhận; giá xuống thấp hơn thì mức này hạ theo.");
  });
  it("gives the record only to a long dip, and says when it adds nothing", () => {
    expect(fallingMeasured(fall(), "Đã đo: x.")).toBe("Đã đo: x.");
    expect(fallingMeasured(fall({ sessions: 20 }), "Đã đo: x.")).toBe("Đã đo: x.");
    expect(fallingMeasured(fall({ below200: true }), "Đã đo: x.")).toBe("Đã đo: x. Giá đang dưới MA200: riêng trong nhóm đó, lùi lâu không khác thường rõ.");
    expect(fallingMeasured(fall({ below200: null }), "Đã đo: x.")).toBe("Đã đo: x. Chưa đủ 200 phiên để biết giá trên hay dưới MA200.");
    expect([fallingMeasured(fall({ sessions: 19 }), "Đã đo: x."), fallingMeasured(gone, "Đã đo: x."), fallingMeasured(fall(), null)]).toEqual([null, null, null]);
  });
});
