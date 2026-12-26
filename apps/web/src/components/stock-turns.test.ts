import { expect, it } from "vitest";
import { type Turns, loneText, turnText } from "./stock-turns";

const m = (k: string, total: string | null = "1") => ({ month: k, missing: total === null ? ["BBB"] : [], total, best: null, worst: null, rose: 1, held: 2 });
const t: Turns = { months: [m("2026-10"), m("2026-11", null), m("2026-12")], stocks: [{ symbol: "AAA", gain: "8" }, { symbol: "BBB", gain: "2" }], leaders: ["AAA"], top_share: "0.8000" };

it("counts only the months worked out and does not conclude early", () => {
  expect(turnText(t)).toBe("Trong 2 tháng tính được, 1 mã từng dẫn đầu (AAA). Chưa đủ 6 tháng nên chưa kết luận.");
  expect(turnText({ ...t, months: Array.from({ length: 6 }, (_, i) => m(`2026-0${i + 1}`)) })).not.toContain("Chưa đủ");
});

it("warns when one stock carries most of the gain, not when it is the only one", () => {
  expect(loneText(t)).toContain("80,0% phần lãi đến từ riêng AAA");
  expect(loneText({ ...t, top_share: "0.5000" })).toBeNull();
  expect(loneText({ ...t, stocks: t.stocks.slice(0, 1), top_share: "1.0000" })).toBeNull();
});
