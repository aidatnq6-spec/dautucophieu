import { describe, expect, it } from "vitest";
import { countsText, readPremium, verdictText, type HurdleRow } from "./return-hurdle";

const r = (over: Partial<HurdleRow>): HurdleRow => ({ symbol: "AAA", since: "2025-12-26", days: 365, put_in: "1000000", gain: "80000", ratio: "0.0800", deposit: "50000", needed: "100000",
  over: "-20000", status: "between", ...over });

describe("Từng mã so với gửi tiết kiệm", () => {
  it("says the verdict against the hurdle in use", () => {
    expect(verdictText(r({}))).toBe("hơn tiền gửi, thiếu 20.000 đ so với mức bạn đòi hỏi");
    expect(verdictText(r({ status: "above", over: "30000" }))).toBe("đạt mức bạn đòi hỏi, dư 30.000 đ");
    expect(verdictText(r({ status: "above", needed: null, over: "30000" }))).toBe("hơn tiền gửi 30.000 đ");
    expect(verdictText(r({ status: "below", needed: null, gain: "41000", over: "-9000" }))).toBe("kém tiền gửi 9.000 đ");
    expect(verdictText(r({ status: "below", gain: "20000", over: "-80000" }))).toBe("kém tiền gửi 30.000 đ");
  });
  it("gives no verdict where there is no basis for one", () => {
    expect(verdictText(r({ status: "early", days: 40 }))).toBe("chưa kết luận: mới nắm 40 ngày");
    expect(verdictText(r({ status: "opening" }))).toContain("không biết ngày mua");
    expect(verdictText(r({ status: "no_price" }))).toContain("chưa có giá");
    expect(verdictText(r({ status: "blocked" }))).toContain("chưa hỗ trợ");
  });
  it("counts the verdicts, or says there are none yet", () => {
    expect(countsText({ above: 2, between: 1, below: 3 }, true)).toBe("Trong 6 mã đã nắm từ 12 tháng: 2 mã đạt mức bạn đòi hỏi, 1 mã chỉ hơn tiền gửi, 3 mã kém tiền gửi.");
    expect(countsText({ above: 2, between: 0, below: 3 }, false)).toBe("Trong 5 mã đã nắm từ 12 tháng: 2 mã hơn tiền gửi, 3 mã kém tiền gửi.");
    expect(countsText({ above: 0, between: 0, below: 0 }, true)).toBe("Chưa mã nào đủ điều kiện để kết luận.");
  });
  it("reads a premium from 0 to 50, or blank", () => {
    expect(readPremium("5,5")).toEqual({ ok: "5.5" });
    expect(readPremium("")).toEqual({ ok: null });
    expect(readPremium("51")).toHaveProperty("error");
  });
});
