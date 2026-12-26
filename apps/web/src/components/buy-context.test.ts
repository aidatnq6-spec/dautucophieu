import { describe, expect, it } from "vitest";
import { type Context, marketLines, priceLines } from "./buy-context";

const MARKET: Context["market"] = { phase: { now: "-0.1840", date: "2026-12-25", band: "bear", peak: { date: "2026-05-04" }, deepest: { depth: "-0.2100" }, rates: { basis: "vietnam", phase: "up" } },
  pe: { date: "2026-12-25", value: "9.9", lower: "0.0310", since: "2015-01-05" }, fx: { value: "26100", date: "2026-12-26", from: "2026-10-25", change: "0.0031" } };
const STOCK: NonNullable<Context["stock"]> = { price: "47100", fair: "60000", low: "50000", high: "80000", gap: "-0.2150", verdict: "cheap", reason: null, own_history: { pe: { now: "8.63", median_5y: "19.86" }, pb: null } };

describe("hai câu hỏi trước khi mua", () => {
  it("answers the first with where the market stands", () => {
    expect(marketLines(MARKET)).toEqual(["VN-Index thấp hơn đỉnh một năm 18,4% (đỉnh 04/05/2026); đợt giảm này sâu nhất 21,0%, thuộc vùng thị trường giá xuống (từ 20%).",
      "P/E của VN-Index 9,9 lần, cao hơn 3,1% số phiên từ 05/01/2015.", "Lãi suất Việt Nam đang tăng trong 6 tháng qua.", "Đô la Mỹ 26.100 đồng, tăng 0,3% từ 25/10/2026."]);
    expect(marketLines({ phase: null, pe: null, fx: null }).every((l) => l.startsWith("Chưa"))).toBe(true);
  });
  it("answers the second with the app's valuation and the stock's own past", () => {
    const lines = priceLines("FPT", STOCK);
    expect(lines[0]).toContain("thấp hơn 21,5% so với mức định giá tham khảo 60.000 đ");
    expect(lines[1]).toBe("P/E 8,6 lần, trung vị 5 năm của chính mã là 19,9 lần.");
    expect(priceLines("ZZZ", null)[0]).toContain("không có trong danh sách theo dõi");
    expect(priceLines("FPT", { ...STOCK, gap: null, fair: null, reason: "Chưa có giá", own_history: null })).toEqual(["Chưa định giá được: chưa có giá."]);
  });
});
