import { describe, expect, it } from "vitest";
import { effectText, fallText, gapVerdict, readOutlook, tooHopeful, verdict } from "./allocation-plan";

const blank = { gain: "", loss: "" };
const grid = { deposit: { gain: "4", loss: "0" }, bond: blank, gold: { gain: "15", loss: "7,5" }, stocks: { gain: "20", loss: "10" }, crypto: blank };

describe("lời, lỗ từng lớp", () => {
  it("leaves a blank layer unset and refuses one half filled or out of range", () => {
    expect(readOutlook(grid)).toEqual({ ok: { deposit: { gain: "4", loss: "0" }, bond: null, gold: { gain: "15", loss: "7.5" }, stocks: { gain: "20", loss: "10" }, crypto: null } });
    expect(readOutlook({ ...grid, bond: { gain: "10", loss: "" } })).toHaveProperty("error");
    expect(readOutlook({ ...grid, stocks: { gain: "20", loss: "120" } })).toHaveProperty("error");
  });
  it("names the layers whose worst year went past the loss typed", () => {
    const typed = { deposit: { gain: "4", loss: "0" }, bond: null, gold: { gain: "15", loss: "7" }, stocks: { gain: "20", loss: "10" }, crypto: null };
    const past = { from: 2014, to: 2025, covered: "1", average: "0.1", losing: 2, worst: { year: 2022, rate: "-0.2", parts: [] }, layers: { deposit: { year: 2025, rate: "0.05" }, gold: { year: 2015, rate: "-0.0692" }, stocks: { year: 2022, rate: "-0.3159" } } };
    expect(tooHopeful(typed, past)).toEqual([{ id: "stocks", typed: 10, rate: -0.3159, year: 2022 }]);
    expect(tooHopeful(typed, null)).toEqual([]);
  });
});

describe("đổi so với giữ nguyên", () => {
  const e = { id: "a", on: "2026-10-01", why: "", to: "2026-12-26", days: 86, moved: [], difference: "0.0150", reason: null };
  it("says how far, and that a short stretch settles nothing", () => {
    expect(effectText(e)).toBe("Từ 01/10/2026 đến 26/12/2026: lời hơn giữ nguyên 1,5 điểm, chưa đủ một quý nên chưa kết luận.");
    expect(effectText({ ...e, days: 120, difference: "-0.0150" })).toContain("kém giữ nguyên 1,5 điểm.");
    expect(effectText({ ...e, days: 120, difference: "0.0002" })).toContain("ngang với giữ nguyên.");
    expect(effectText({ ...e, difference: null, reason: "first" })).toContain("Đặt lần đầu");
  });
});

describe("giảm sâu nhất từ đỉnh", () => {
  const f = { rate: "-0.1986", peak: "2018-03", trough: "2020-03", back: "2020-11", missing: 1 };
  it("names the peak, the trough and the way back, and what was left out", () => {
    expect(fallText(f)).toBe("Từ đỉnh cuối tháng 03/2018 đến đáy cuối tháng 03/2020, về lại mức cũ vào tháng 11/2020. 1 tháng thiếu giá nên không tính.");
    expect(fallText({ ...f, back: null, missing: 0 })).toContain("chưa về lại mức cũ trong các năm này.");
    expect(fallText({ ...f, rate: "0.0000", missing: 0 })).toBe("Tính theo cuối tháng, chưa lần nào giảm từ đỉnh.");
  });
  it("says plainly when the store does not back the rule", () => {
    expect(verdict(false)).toContain("chưa ủng hộ rõ");
    expect(verdict(null)).toBe("Chưa đủ số để kiểm.");
  });
});

describe("E/P so với lợi suất 10 năm", () => {
  it("says what each yardstick did, or that it cannot tell", () => {
    expect(gapVerdict(false, true)).toBe("Khoảng cách chưa báo trước được gì: sau khi rộng, VN-Index không tốt hơn sau khi hẹp một cách nhất quán. Riêng P/E rẻ hay đắt thì có tách được.");
    expect(gapVerdict(true, false)).toContain("cũng không tách được");
    expect(gapVerdict(null, true)).toBe("Chưa đủ số để kiểm.");
  });
});
