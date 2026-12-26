import { describe, expect, it } from "vitest";
import { debtLines, type DebtUseView } from "./debt-use";

const v = (over: Partial<DebtUseView>): DebtUseView => ({ debt: { live: "500", consume: "250", invest: "400", unset: "0" }, unset: [], no_balance: [], consumables: "500", consumables_missing: [], consumer_assets: "2500",
  consumer_ratio: "0.3000", invest_assets: "2000", invest_ratio: "0.2000", net_worth_with: "3350", payment: "11", income: "50", payment_ratio: "0.2200", over: false, debt_ceiling: "40", income_from: { source: "cashflow", months: ["2026-12"] }, ...over });

describe("Nợ tiêu dùng và nợ đầu tư", () => {
  it("sets each debt against its own assets", () => {
    expect(debtLines(v({}))).toEqual([
      ["Nợ cho nhà để ở và tiêu dùng", "750 đ · bằng 30,0% nhà để ở và tài sản tiêu dùng (2.500 đ)"],
      ["Nợ cho đầu tư", "400 đ · bằng 20,0% tài sản đầu tư (2.000 đ)"],
      ["Trả nợ tháng này so với thu nhập", "11 đ · 22,0% thu nhập (50 đ)"],
    ]);
  });
  it("says what is missing instead of a ratio", () => {
    const lines = Object.fromEntries(debtLines(v({ unset: ["Vay A"], consumer_ratio: null, invest_ratio: null, payment_ratio: null, income: null })));
    expect(lines["Nợ cho nhà để ở và tiêu dùng"]).toBe("750 đ · chưa tính tỷ lệ: còn khoản vay chưa chọn mục đích hoặc chưa có dư nợ");
    expect(lines["Trả nợ tháng này so với thu nhập"]).toBe("11 đ · chưa so được: chưa có thu nhập ở Thu chi hằng tháng hay Sức khỏe tài chính");
  });
  it("says a debt with nothing behind it", () => {
    expect(debtLines(v({ consumer_assets: "0", consumer_ratio: null }))[0][1]).toBe("750 đ · không có nhà để ở hay tài sản tiêu dùng nào trong sổ");
    expect(debtLines(v({ debt: { live: "0", consume: "0", invest: "0", unset: "0" } }))[0][1]).toBe("không có");
  });
});
