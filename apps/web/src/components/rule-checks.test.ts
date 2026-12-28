import { describe, expect, it } from "vitest";
import { byChance, hiddenText, inLesson, isClear, lessonsOf, ruleLead, type Rule, type Strategy, wayLead } from "./rule-checks";

const rule = (verdict: Rule["verdict"], few = false): Rule => {
  const h = { n: 10, windows: 9, median: 0.01, usual: 0, won: 0.5, usual_won: 0.5, gap: 0.01, verdict: few ? "few" as const : "none" as const };
  return { id: `r${Math.random()}`, lesson: "Bài 01", scope: "stocks", expect: "better", text: "x", h: { "20": h, "60": h }, verdict };
};

describe("rule checks", () => {
  it("counts the conclusions in one line and leaves out those nobody got", () => {
    expect(ruleLead([rule("none"), rule("none"), rule("opposite")])).toBe("3 quy tắc: không quy tắc nào cho kết quả như bài nói, 1 ngược lại, 2 không thấy khác biệt.");
    expect(ruleLead([rule("yes"), rule("few")])).toBe("2 quy tắc: 1 có như bài nói, 1 chưa đủ lần gặp.");
  });
  it("names only the ways that beat holding in both periods", () => {
    const s = (id: Strategy["id"], grew: number): Strategy => ({ id, grew, worst: -0.3, changes: 1, inside: 1 });
    expect(wayLead([s("hold", 4.98), s("ma20", 7.59)], [s("hold", 2.72), s("ma20", 2.29)])).toMatch(/^Không cách nào hơn mua rồi giữ/);
    expect(wayLead([s("hold", 4.98), s("ma50_200", 5.5)], [s("hold", 2.72), s("ma50_200", 3)])).toBe("Hơn mua rồi giữ ở cả hai giai đoạn: giữ khi MA50 trên MA200.");
    expect(wayLead([s("hold", 4.98)], [])).toBeNull();
  });
  it("filters by lesson, with the rules from no lesson last under their own name", () => {
    expect(lessonsOf([{ lesson: "Ngoài khóa" }, { lesson: "Bài 01, 02" }, { lesson: "Bài 01" }, { lesson: "Ngoài khóa" }])).toEqual(["01", "02", "Ngoài khóa"]);
    expect(lessonsOf([{ lesson: "Cao cấp, Bài 01" }, { lesson: "Bài 01" }])).toEqual(["01", "Cao cấp, Bài 01"]);
    expect(["Bài 01, 02", "Cao cấp, Bài 01"].map((l) => [inLesson({ lesson: l }, "01"), inLesson({ lesson: l }, "Cao cấp, Bài 01")])).toEqual([[true, false], [false, true]]);
  });
  it("keeps the clear results at first and says how many are left out", () => {
    expect((["yes", "opposite", "mixed", "none", "few"] as const).map((v) => isClear(rule(v)))).toEqual([true, true, true, false, false]);
    expect(hiddenText([rule("yes"), rule("none"), rule("few")], false)).toBe("Đang ẩn 2 trong 3 quy tắc vì không thấy khác biệt rõ hoặc chưa đủ lần gặp.");
    expect(hiddenText([rule("none")], true)).toBe("Không quy tắc nào của bài này cho kết quả rõ; 1 quy tắc đang ẩn.");
    expect(hiddenText([rule("opposite")], true)).toBeNull();
  });
  it("says how many differences luck alone would give", () => {
    expect(byChance(Array.from({ length: 15 }, () => rule("none")))).toEqual({ tests: 30, luck: "1,5" });
    expect(byChance([rule("few", true)])).toEqual({ tests: 0, luck: "0,0" });
  });
});
