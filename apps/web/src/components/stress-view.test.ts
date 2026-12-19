import { expect, it } from "vitest";
import { applyScenario, parsePct, percentField, portfolioBeta, portfolioBetaLine } from "./stress-view";

const row = (symbol: string, over: Record<string, unknown> = {}) => ({ symbol, shares: 100, price: "60000", value: "6000000", cost: "50000", beta: "1.2",
  oil: null, usd: null, oil_note: "Quan hệ không rõ (|t| < 2)", usd_note: "Chưa đủ dữ liệu để đo", ...over });

it("prices a market fall by beta and names what could not be counted", () => {
  const out = applyScenario({ rows: [row("FPT"), row("HPG", { beta: null }), row("VCB", { price: null, value: null })], threshold: "0.30", tolerance: null },
    { market: -0.2, oil: 0, usd: 0 });
  expect(out.rows[0]).toMatchObject({ symbol: "FPT", move: -0.24, change: -1440000 });
  expect(out.total).toBe(-1440000);
  expect(out.pct).toBeCloseTo(-0.24);
  expect(out.excluded).toEqual([{ symbol: "HPG", reason: "Thiếu beta (VNDirect)" }, { symbol: "VCB", reason: "Chưa có giá" }]);
});

it("adds a clear factor relation and notes an unclear one as not counted", () => {
  const out = applyScenario({ rows: [row("FPT", { beta: null, oil: "-0.150" }), row("HPG")], threshold: "0.30", tolerance: null }, { market: 0, oil: 0.3, usd: 0 });
  expect(out.rows.find((r) => r.symbol === "FPT")).toMatchObject({ move: -0.045, notes: [] });
  expect(out.rows.find((r) => r.symbol === "HPG")).toMatchObject({ move: 0, notes: ["Dầu: chưa tính (Quan hệ không rõ (|t| < 2))"] });
});

it("compares with the owner's stated tolerance and the drawdown threshold", () => {
  const inputs = { rows: [row("FPT", { price: "40000", value: "4000000" })], threshold: "0.30", tolerance: { answer: "B", limit: "0.10", label: "x" } };
  const out = applyScenario(inputs, { market: -0.15, oil: 0, usd: 0 });
  expect(out.overTolerance).toBe(true);  // −18% against a stated 10%
  expect(out.rows[0].crossesThreshold).toBe(true);  // 40 000 × 0,82 = 32 800: 34,4% under the cost of 50 000, past 30%
  expect(applyScenario(inputs, { market: -0.1, oil: 0, usd: 0 }).rows[0].crossesThreshold).toBe(false);  // 35 200: −29,6%
  expect(applyScenario(inputs, { market: -0.05, oil: 0, usd: 0 }).overTolerance).toBe(false);
});

it("never loses more than a holding is worth, and names a holding already past the threshold", () => {
  const out = applyScenario({ rows: [row("FPT", { beta: "2.5" }), row("HPG", { price: "30000", value: "3000000" })], threshold: "0.30", tolerance: null },
    { market: -0.45, oil: 0, usd: 0 });
  expect(out.rows[0]).toMatchObject({ move: -1, change: -6000000 });
  expect(out.rows[0].notes).toContain("Ước tính vượt −100%, đã chặn ở −100%");
  expect(out.rows[1].notes).toContain("Đã thấp hơn giá vốn quá ngưỡng từ trước");
});

it("says the tolerance verdict covers only what was counted, and treats the stated limit itself as within it", () => {
  const tolerance = { answer: "A", limit: "0.05", label: "x" };
  const partial = applyScenario({ rows: [row("FPT"), row("VCB", { beta: null })], threshold: "0.30", tolerance }, { market: -0.5, oil: 0, usd: 0 });
  expect(partial.uncounted).toBe(6000000);
  const exact = applyScenario({ rows: [row("FPT", { beta: "1" })], threshold: "0.30", tolerance }, { market: -0.05, oil: 0, usd: 0 });
  expect(exact.overTolerance).toBe(false);  // "đến 5 triệu" includes 5%
});

it("reads percentages as typed: a unicode minus, a comma, and nothing at all", () => {
  expect(parsePct("−20")).toBeCloseTo(-0.2);
  expect(parsePct("–7,5")).toBeCloseTo(-0.075);
  expect(parsePct(" 30 ")).toBeCloseTo(0.3);
  expect(parsePct("")).toBeNull();
  expect(parsePct("abc")).toBeNull();
  expect(percentField("-0.4567")).toBe("-45.67");
  expect(percentField("0.07")).toBe("7");
});

it("holds each holding to its basket's level, and names one whose basket does not remind", () => {
  const rows = [row("FPT", { price: "40000", value: "4000000", rule: { source: "basket", basket: "Ngắn hạn", threshold: "0.40" } }),
    row("HPG", { price: "40000", value: "4000000", rule: { source: "off", basket: "Dài hạn", threshold: null } })];
  const out = applyScenario({ rows, threshold: "0.30", tolerance: null }, { market: -0.15, oil: 0, usd: 0 });
  expect(out.rows[0]).toMatchObject({ crossesThreshold: false, threshold: 0.4 });  // −34,4% is inside the basket's 40%
  expect(out.rows[1]).toMatchObject({ crossesThreshold: false, threshold: null });
  expect(out.rows[1].notes).toContain("Không có ngưỡng (giỏ Dài hạn: không nhắc)");
});

it("weighs each holding's beta by its value and splits the book into defensive and aggressive (CGBA buổi 6, 19/12/2026)", () => {
  const rows = [row("FPT", { value: "6000000", beta: "0.8" }), row("SSI", { value: "4000000", beta: "1.3" }), row("HPG", { beta: null }),
    row("VCB", { price: null, value: null, beta: "0.9" })];
  const b = portfolioBeta(rows)!;
  expect(b.beta).toBeCloseTo(1.0);  // 0,6 × 0,8 + 0,4 × 1,3
  expect(b.defensive).toBeCloseTo(0.6);
  expect(b.aggressive).toBeCloseTo(0.4);
  expect(b.missing).toEqual(["HPG", "VCB"]);
  expect(portfolioBetaLine(b)).toBe("Beta danh mục 1,00 (bình quân theo giá trị, beta VNDirect): phòng thủ (β < 1) 60% giá trị, tấn công (β > 1) 40%. "
    + "VN-Index giảm 10% thì phần đã tính ước giảm 10,0%. Chưa tính: HPG, VCB (thiếu beta hoặc giá).");
  expect(portfolioBeta([row("HPG", { beta: null })])).toBeNull();
  expect(portfolioBetaLine(portfolioBeta([row("FPT", { beta: "1" })]))).toBe("Beta danh mục 1,00 (bình quân theo giá trị, beta VNDirect): phòng thủ (β < 1) 0% giá trị, tấn công (β > 1) 0%. "
    + "VN-Index giảm 10% thì phần đã tính ước giảm 10,0%.");
});
