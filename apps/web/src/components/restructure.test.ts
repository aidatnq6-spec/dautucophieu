import { expect, it } from "vitest";
import { type Plan, planRows, readTargets, worthText } from "./restructure";

const line = (symbol: string, percent: string) => ({ symbol, percent, held: false });
const col = (c: object) => ({ cash: "0.0000", count: 1, beta: "1.37", missing: [], twins: 0, pairs: 0, volatility: "0.3051", index_correlation: "0.88", fall: "0.2500", grew: "0.1000", ...c });
const cost = { sold: "0", bought: "0", tax: "28000", fee: "42000" };
const plan = { total: "1", now: col({}), plan: col({ cash: "0.2800", beta: "0.95", volatility: "0.2112" }), cash_only: col({ cash: "0.2800", beta: "0.99", volatility: "0.2197" }), orders: [], cost, cash_cost: { ...cost, fee: null }, short: [], cash_negative: false, span: null } as Plan;

it("reads the weights and leaves the rest as cash", () => {
  expect(readTargets([line("fpt", "40,5"), line("MBB", "30"), line("", "")])).toEqual({ targets: { FPT: "40.5", MBB: "30" }, cash: 29.5 });
  expect(readTargets([line("FPT", "60"), line("MBB", "50")])).toEqual({ error: "Các mã cộng lại 110,0%, vượt 100%." });
  expect(readTargets([line("FPT", "60"), line("FPT", "5")])).toEqual({ error: "FPT bị nhập hai lần." });
  expect(readTargets([line("", "5")])).toHaveProperty("error");
});

it("tells what the swap added beyond the cash, on the lesson's own figures", () => {
  expect(worthText(plan)).toBe("Dao động giảm 9,4 điểm phần trăm. Chỉ đổi mức tiền mặt đã giảm 8,5 điểm phần trăm; việc đổi mã làm giảm thêm 0,9 điểm phần trăm.");
  expect(worthText({ ...plan, cash_only: plan.now })).toContain("Tiền mặt gần như giữ nguyên");
  expect(worthText({ ...plan, plan: { ...plan.plan, volatility: null } })).toBeNull();
});

it("says what is missing instead of leaving it out", () => {
  const rows = planRows({ ...plan, plan: { ...plan.plan, beta: null, missing: ["NEW"], volatility: null } });
  expect(rows.find((r) => r[0] === "Beta cả tài khoản")![2]).toBe("thiếu beta NEW");
  expect(rows.find((r) => r[0] === "Dao động một năm")![2]).toBe("chưa đủ giá");
  expect(rows[rows.length - 1][3]).toContain("(chưa gồm phí)");
});
