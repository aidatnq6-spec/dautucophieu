import { describe, expect, it } from "vitest";
import { byChance, cutsText, faded, flips, hiddenText, opposedText, inLesson, isClear, isNear, lessonsOf, nearText, periodLead, ruleLead, type Rule, type Strategy, wayLead } from "./rule-checks";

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
  it("says at how many starts a difference is clear, and nothing for a result kept before", () => {
    const o = rule("none").h["20"];
    expect(cutsText({ ...o, verdict: "yes", cuts: 20, clear: 14 })).toBe(", rõ ở 14/20 cách chia");
    expect(cutsText({ ...o, cuts: 20, clear: 7 })).toBe(", chỉ rõ ở 7/20 cách chia");
    expect(cutsText({ ...o, cuts: 20, clear: 0 })).toBe("");
    expect([cutsText({ ...o, verdict: "opposite" }), cutsText(o)]).toEqual([", rõ", ""]);
  });
  it("marks a conclusion that hangs on a horizon near half of the starts", () => {
    const at = (verdict: Rule["verdict"], a: number, b: number, cuts = 20): Rule => { const r = rule(verdict), one = (clear: number) => ({ ...r.h["20"], cuts, clear, verdict: clear * 2 > cuts ? "yes" as const : "none" as const });
      return { ...r, h: { "20": one(a), "60": one(b) } }; };
    expect([at("yes", 11, 0), at("yes", 12, 10), at("none", 9, 2), at("none", 0, 10)].map(isNear)).toEqual([true, true, true, true]);
    expect([at("yes", 13, 0), at("yes", 11, 20), at("none", 8, 3), at("few", 10, 10)].map(isNear)).toEqual([false, false, false, false]);  // 11 and 20: the other horizon carries it
    expect([rule("yes"), at("yes", 11, 0, 5)].map(isNear)).toEqual([false, false]);  // kept before 30/12/2026, or cut otherwise than measured
    expect(nearText([at("yes", 11, 0), at("none", 9, 2), at("none", 0, 10), at("yes", 20, 0)])).toBe("3 quy tắc sát ngưỡng: 1 đang ghi là rõ, 2 đang ghi là không thấy. Lần tính sau có thể đổi kết luận dù giá hầu như không đổi.");
    expect(nearText([at("yes", 20, 0)])).toBeNull();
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
  const halves = (verdict: Rule["verdict"], before: Rule["verdict"], since: Rule["verdict"]): Rule => {
    const r = rule(verdict), part = (v: Rule["verdict"]) => ({ n: 100, windows: 20, gap: 0.01, verdict: v });
    if (verdict === "yes" || verdict === "opposite") r.h["20"] = { ...r.h["20"], verdict };
    return { ...r, periods: { before: { "20": part(before), "60": part("none") }, since: { "20": part(since), "60": part("none") } } };
  };
  it("finds the rules whose two periods are clear and opposite, at the same horizon", () => {
    expect(flips(halves("none", "yes", "opposite"))).toBe(true);
    expect([halves("yes", "yes", "yes"), halves("yes", "yes", "none"), rule("none")].map(flips)).toEqual([false, false, false]);
    const apart = halves("none", "yes", "none");
    apart.periods!.since["60"].verdict = "opposite";
    expect(flips(apart)).toBe(false);
  });
  it("says both periods of such a rule, at the horizons where they are opposite only", () => {
    const r = halves("none", "yes", "opposite");
    r.periods!.before["20"].gap = 0.0095; r.periods!.since["20"].gap = -0.0167;
    expect(opposedText(r, "2021-07-01")).toBe("hai giai đoạn trái nhau: sau 20 phiên, trước 7/2021 hơn ngày thường 1,0 điểm %, từ đó kém 1,7");
    r.periods!.before["60"] = { n: 1, windows: 20, gap: -0.02, verdict: "opposite" }; r.periods!.since["60"] = { n: 1, windows: 20, gap: 0.0301, verdict: "yes" };
    expect(opposedText(r, "2021-07-01")).toContain("; sau 60 phiên, trước 7/2021 kém ngày thường 2,0 điểm %, từ đó hơn 3,0");
    expect([opposedText(halves("yes", "yes", "none"), "2021-07-01"), opposedText(rule("none"), "2021-07-01"), opposedText(r, null), opposedText(null, "2021-07-01")]).toEqual([null, null, null, null]);
  });
  it("tells a clear result that is no longer clear in one of the periods", () => {
    expect([halves("yes", "yes", "none"), halves("yes", "none", "yes"), halves("none", "yes", "none"), rule("yes")].map((r) => [faded(r, "before"), faded(r, "since")])).toEqual([[false, true], [true, false], [false, false], [false, false]]);
  });
  it("sums up the split in one line, and says nothing for a result kept before it existed", () => {
    expect(periodLead([rule("yes")], "2021-07-01")).toBeNull();
    expect(periodLead([halves("none", "yes", "opposite"), halves("yes", "yes", "none"), halves("yes", "none", "yes")], "2021-07-01"))
      .toBe("Tách ở 7/2021: 1 quy tắc cho hai kết quả rõ mà trái nhau, trong đó 1 đang đọc là không thấy khác biệt. Trong 2 quy tắc có kết quả rõ, 1 không còn rõ khi chỉ tính trước 7/2021 và 1 không còn rõ khi chỉ tính từ 7/2021.");
    expect(periodLead([halves("yes", "yes", "yes")], "2021-07-01")).toBe("Tách ở 7/2021: không quy tắc nào cho hai kết quả rõ mà trái nhau. Trong 1 quy tắc có kết quả rõ, 0 không còn rõ khi chỉ tính trước 7/2021 và 0 không còn rõ khi chỉ tính từ 7/2021.");
  });
});
