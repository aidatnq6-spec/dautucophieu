import { describe, expect, it } from "vitest";
import { qualitySummary, splitSigns, stepGroups, stepTally, type Quality } from "./report-quality";

const sign = (id: string, flag: boolean | null) => ({ id, label: id, flag, detail: "" });
const step = (n: number, title: string, ids: string[], flagged: number, evaluated: number) =>
  ({ step: n, title, question: `câu hỏi ${n}`, ids, flagged, evaluated });

describe("stepGroups (Quy trình điều tra 5 bước, 13/12/2026)", () => {
  const q: Quality = { applicable: true, reason: null, f_score: null,
    signs: [sign("accruals", true), sign("loss_streak", false), sign("cip_growth", null)],
    steps: [step(1, "Động cơ", ["loss_streak"], 0, 1), step(2, "Khoanh vùng", [], 0, 0), step(3, "Dồn tích", ["accruals"], 1, 1),
      step(4, "Biến đổi tài sản", ["cip_growth"], 0, 0), step(5, "Chất lượng lợi nhuận", [], 1, 2)] };

  it("puts each sign under its step in the order the backend gave, and leaves the summary step without signs", () => {
    const groups = stepGroups(q);
    expect(groups?.map((g) => [g.step, g.signs.map((s) => s.id)])).toEqual(
      [[1, ["loss_streak"]], [2, []], [3, ["accruals"]], [4, ["cip_growth"]], [5, []]]);
  });

  it("falls back to no groups when the stored result predates the steps", () => {
    expect(stepGroups({ ...q, steps: undefined })).toBeNull();
  });

  it("counts what is on and what could be read", () => {
    expect(stepTally(step(3, "Dồn tích", ["a", "b", "c"], 1, 2))).toBe("1 dấu hiệu bật / 2 đánh giá được");
    expect(stepTally(step(2, "Khoanh vùng", [], 0, 0))).toBe("chưa có dấu hiệu nào đánh giá được");
  });
});

describe("splitSigns (Thu gọn dấu hiệu tắt, 13/12/2026)", () => {
  it("keeps the signs that are on or could not be read in order, and sets the ones that are off aside", () => {
    const { shown, off } = splitSigns([sign("a", false), sign("b", true), sign("c", null), sign("d", false)]);
    expect(shown.map((s) => s.id)).toEqual(["b", "c"]);
    expect(off.map((s) => s.id)).toEqual(["a", "d"]);
  });
});

describe("qualitySummary (Tổng quan of a ticker's page, 22/12/2026)", () => {
  const sign = (id: string, flag: boolean | null) => ({ id, label: id, flag, detail: "" });
  const f = { year: "2025", score: 7, evaluated: 9, level: "strong" as const, criteria: [] };
  it("gives the score, the level and the signs that are on", () => {
    const q: Quality = { applicable: true, reason: null, signs: [sign("a", true), sign("b", false), sign("c", true), sign("d", null)], f_score: f };
    expect(qualitySummary(q)).toBe("F-Score năm 2025: 7/9 tiêu chí đánh giá được · mức mạnh · 2 dấu hiệu cần xem kỹ");
  });
  it("names the sector health score and says when no sign is on", () => {
    const q: Quality = { applicable: true, reason: null, signs: [sign("a", false)],
      f_score: { ...f, kind: "health", title: "Sức khỏe ngân hàng", level: null, score: 3, evaluated: 4 } };
    expect(qualitySummary(q)).toBe("Sức khỏe ngân hàng 2025: 3/4 tiêu chí đánh giá được · không dấu hiệu nào cần xem kỹ");
  });
  it("gives the reason when there is no score", () => {
    expect(qualitySummary({ applicable: false, reason: "Chưa có báo cáo tài chính.", signs: [], f_score: null })).toBe("Chưa có báo cáo tài chính.");
  });
});
