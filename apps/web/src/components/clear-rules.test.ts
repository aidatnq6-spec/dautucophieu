import { describe, expect, it } from "vitest";
import { againstWhat, type ClearRule, changeLines, fadedText, gapText, noteText, ownCount, shortCount, split, whenText } from "./clear-rules";

const rule = (id: string, over: Partial<ClearRule> = {}): ClearRule => ({ id, lesson: "Bài 03", text: id, way: "worse", as_told: true, state: true, gaps: { "20": -0.009, "60": -0.022 }, matched: 1, common: false, ...over });

describe("Mã theo dõi theo các quy tắc có kết quả rõ", () => {
  it("tells the measured gap of the clear horizons only, and when it was", () => {
    expect(gapText(rule("a"))).toBe("−0,9% sau 20 phiên, −2,2% sau 60 phiên");
    expect(gapText(rule("a", { gaps: { "20": 0.0268 } }))).toBe("+2,7% sau 20 phiên");
    const m = { id: "a", ago: 3, on: "2026-12-22" };
    expect(whenText(rule("a"), m)).toBe("đang có");
    expect(whenText(rule("a", { state: false }), m)).toBe("3 phiên trước (22/12/2026)");
    expect(whenText(rule("a", { state: false }), { ...m, ago: 0 })).toBe("phiên này");
  });
  it("says from when a rule is no longer clear, and nothing for the others", () => {
    expect([fadedText(rule("a", { faded_from: "2021-07-01" })), fadedText(rule("a", { faded_from: null })), fadedText(rule("a"))]).toEqual(["không còn rõ từ 7/2021", null, null]);
  });
  it("names the lesson a result went against, or the common reading when the rule is from no lesson", () => {
    expect([againstWhat({ lesson: "Bài 01" }), againstWhat({ lesson: "Elliott, Donchian" }), againstWhat({ lesson: "Ngoài khóa" })]).toEqual(["bài", "bài", "cách hiểu thường gặp"]);
  });
  it("keeps the overbought break of a flat edge apart from a close over an old high (Chuyên đề Donchian)", () => {
    expect(noteText("ell_edge_hot")).toContain("khác với vượt đỉnh cũ lúc RSI từ 70");
    expect(noteText("ell_week_edge")).toContain("khung Ngày thì ngược lại");
    expect(noteText("a")).toBeNull();
  });
  it("lists the changes by rule for the tickers kept by the filter", () => {
    expect(changeLines({ b: ["HPG"], a: ["FPT", "HPG"] }, { a: rule("a"), b: rule("b") }, (s) => s === "FPT")).toEqual([{ id: "a", text: "a", way: "worse", who: ["FPT"] }]);
  });
  it("lists a bad rule added after the count was measured, without counting it", () => {
    const rules = { a: rule("a"), b: rule("b", { counted: false }) };
    const got = split({ matches: ["a", "b"].map((id) => ({ id, ago: 0, on: "2026-12-25" })) }, rules);
    expect([got.worse.length, got.counted]).toEqual([2, 1]);
  });
  it("counts a ticker's own rules in one line, those outside the measured count apart", () => {
    const of = (worse: number, counted: number, better: number) => ownCount({ worse: Array(worse).fill(null), counted, better: Array(better).fill(null) });
    expect([of(7, 5, 0), of(2, 2, 1), of(2, 0, 0), of(0, 0, 3), of(0, 0, 0)]).toEqual(["5 xấu, thêm 2 không tính vào mức 5", "2 xấu · 1 tốt", "2 xấu không tính vào mức 5", "3 tốt", null]);
  });
  it("counts all the bad ones together on a narrow line", () => {
    const of = (worse: number, better: number) => shortCount({ worse: Array(worse).fill(null), better: Array(better).fill(null) });
    expect([of(7, 1), of(2, 0), of(0, 3), of(0, 0)]).toEqual(["7 xấu · 1 tốt", "2 xấu", "3 tốt", "không có quy tắc riêng"]);
  });
  it("keeps the rules half the list matches apart from the ticker's own", () => {
    const rules = { a: rule("a", { common: true }), b: rule("b"), c: rule("c", { way: "better" }) };
    const got = split({ matches: ["a", "b", "c"].map((id) => ({ id, ago: 0, on: "2026-12-25" })) }, rules);
    expect([got.worse.map((m) => m.id), got.better.map((m) => m.id), got.shared]).toEqual([["b"], ["c"], 1]);
  });
});
