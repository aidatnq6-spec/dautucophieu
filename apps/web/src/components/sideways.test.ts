import { expect, it } from "vitest";
import { runText, turnoverText } from "./sideways";

const run = { from: "2026-08-01", to: "2026-12-25", sessions: 100, low: "1500.10", high: "1620.40", last: "1573.14", sideways: true };
const t = { from: "2026-08-01", to: "2026-12-25", bought: "1", sold: "1", average: "1", share: "0.1500", status: "over" as const, cost: "250000", orders: 4, opening: false };

it("names the band and whether it has lasted long enough", () => {
  expect(runText(run)).toBe("Thị trường đang đi ngang: VN-Index nằm giữa 1.500 và 1.620 điểm suốt 100 phiên, từ 01/08/2026.");
  expect(runText({ ...run, sessions: 20, sideways: false })).toContain("chưa đủ 60 phiên");
});

it("judges the turnover only while the market is flat", () => {
  expect(turnoverText(t, true)).toBe("Trong đoạn này bạn đã xoay 15,0% danh mục qua 4 lần khớp, trả 250.000 đ phí và thuế. Như vậy là vượt mức 5–10% của bài cho lúc thị trường đi ngang.");
  expect(turnoverText(t, false)).not.toContain("5–10%");
  expect(turnoverText({ ...t, orders: 0, status: "under" }, true)).toContain("ngồi yên");
});
