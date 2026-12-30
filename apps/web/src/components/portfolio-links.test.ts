import { describe, expect, it } from "vitest";
import { type Look, changeRows, pairText, riskText, SIZE_NOTE, SIZE_RECORD, sizeText } from "./portfolio-links";

const LOOK: Look = { count: 6, size: "ok", effective: "5.8", short: [], pairs: [{ a: "HPG", b: "SSI", correlation: "0.63", twin: true, same_sector: false }, { a: "FPT", b: "REE", correlation: "0.21", twin: false, same_sector: false }],
  volatility: { portfolio: "0.2134", alone: "0.3163", sessions: 250, from: "2025-12-23", to: "2026-12-25" }, sectors: [{ name: "Thép", weight: "0.4000" }], market_volatility: "0.1910", kinds: {}, beta: { portfolio: "0.79", level: "defend", rows: [], missing: [] },
  groups: { groups: { cyclical: "0.5000", defensive: "0.1000" } } };

describe("cấu trúc danh mục", () => {
  it("says how many, and when the money is not spread as the count suggests", () => {
    expect(sizeText(LOOK)).toBe("Bạn đang nắm 6 mã có giá: trong mức 5 đến 8 mã của bài.");
    expect(sizeText({ ...LOOK, effective: "3.2" })).toContain("mức chia chỉ như 3,2 mã đều nhau");
    expect(sizeText({ ...LOOK, count: 2, size: "few", effective: "2.0" })).toContain("dưới 4 mã");
  });
  it("counts the pairs that move together, and those across sectors", () => {
    expect(pairText(LOOK)).toBe("1/2 cặp đi sát nhau (từ 0,60 trở lên), trong đó 1 cặp khác ngành.");
    expect(pairText({ ...LOOK, pairs: [LOOK.pairs[1]] })).toBe("Không cặp nào đi sát nhau (từ 0,60 trở lên). Cao nhất là FPT và REE: 0,21.");
    expect(pairText({ ...LOOK, pairs: [] })).toBeNull();
  });
  it("does not judge a ledger under a year", () => {
    expect(riskText({ sessions: 40, needed: 250, reason: "short" })).toContain("mới có 40 phiên");
    expect(riskText({ sessions: 260, needed: 250, reason: null })).toBeNull();
  });
  it("sets before beside after, only for the kinds that move", () => {
    const after: Look = { ...LOOK, count: 7, beta: { portfolio: null, level: null, rows: [], missing: ["ZZZ"] }, groups: { groups: { cyclical: "0.6000", defensive: "0.1000" } } };
    const rows = changeRows({ before: LOOK, after, twins: [] });
    expect(rows).toContainEqual(["Beta danh mục", "0,79", "thiếu beta ZZZ"]);
    expect(rows).toContainEqual(["Nhóm chu kỳ và ngân hàng", "50,0%", "60,0%"]);
    expect(rows.some(([k]) => k.includes("phòng thủ"))).toBe(false);
  });
});

describe("how many tickers (Elliott, Bài 15, 30/12/2026)", () => {
  it("sets the two lessons side by side with what more tickers took away", () => {
    expect(SIZE_RECORD.map((r) => r.count)).toEqual([1, 3, 5, 8, 10, 15, 20, 30]);
    const [behind, lost] = [SIZE_RECORD.map((r) => r.behind), SIZE_RECORD.map((r) => r.lost)];
    expect(behind).toEqual([...behind].sort((a, b) => b - a));  // each step away from one ticker leaves less to luck
    expect(lost).toEqual([...lost].sort((a, b) => b - a));
    expect(SIZE_NOTE).toContain("5 đến 8 mã");
    expect(SIZE_NOTE).toContain("3 đến 5 mã");
    expect(SIZE_NOTE).toContain("ngẫu nhiên");
  });
});
