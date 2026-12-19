import { describe, expect, it } from "vitest";
import { balanceText, budgetText, disbursementText } from "./fiscal-policy";

describe("Tài khóa và phối hợp chính sách (MAI buổi 3, 19/12/2026)", () => {
  it("gives a budget figure with its share of the plan and change, or says the report lacks it", () => {
    expect(budgetText("Tổng chi", "2300.4", "72", "12")).toBe("Tổng chi: 2.300,4 nghìn tỷ đồng, bằng 72,0% dự toán năm, tăng 12,0% so cùng kỳ.");
    expect(budgetText("Vốn đầu tư", "900.5", "70.4", "-0.5", "kế hoạch")).toBe("Vốn đầu tư: 900,5 nghìn tỷ đồng, bằng 70,4% kế hoạch năm, giảm 0,5% so cùng kỳ.");
    expect(budgetText("Vốn đầu tư")).toBe("Vốn đầu tư: báo cáo tháng này không có số.");
  });
  it("says which side of the budget is larger", () => {
    expect(balanceText("299.6")).toBe("Thu nhiều hơn chi 299,6 nghìn tỷ đồng từ đầu năm.");
    expect(balanceText("-10")).toBe("Chi nhiều hơn thu 10,0 nghìn tỷ đồng từ đầu năm.");
  });
  it("sets disbursement against the same months of the year before", () => {
    const g = { thang: "2026-11-30", ke_hoach: "70.4", nam_truoc: "72.8", chenh: "-2.4" };
    expect(disbursementText(g)).toBe("Đến tháng 11/2026 đạt 70,4% kế hoạch năm, cùng kỳ năm trước 72,8%: chậm hơn cùng kỳ 2,4 điểm.");
    expect(disbursementText({ ...g, chenh: "2" })).toContain("nhanh hơn cùng kỳ 2,0 điểm");
    expect(disbursementText({ ...g, chenh: "0" })).toContain("bằng cùng kỳ");
  });
});
