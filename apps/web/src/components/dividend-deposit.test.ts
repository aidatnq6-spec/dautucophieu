import { expect, it } from "vitest";
import { type DividendView, overText } from "./dividend-deposit";

const row = (symbol: string, net: string | null, over: string | null, years: number) => ({ symbol, reason: net === null ? "no_price" as const : null, cash: "1000", yield: net, net, over, years, of: 4, held: false });

it("counts the stocks paying over a deposit, and those that pay every year", () => {
  const view: DividendView = { rows: [row("AAA", "0.1045", "0.0481", 4), row("BBB", "0.0800", "0.0236", 2), row("CCC", "0.0300", "-0.0264", 4), row("DDD", null, null, 0)], unread: [], since: 2022, tax: "0.05",
    deposit: { rate: "0.0564", date: "2026-12-26" } };
  expect(overText(view)).toBe("2/3 mã trả cổ tức tiền mặt sau thuế cao hơn lãi gửi 12 tháng (5,6%); trong đó 1 mã năm nào cũng trả từ 2022.");
  expect(overText({ ...view, deposit: null })).toContain("chưa so được");
});
