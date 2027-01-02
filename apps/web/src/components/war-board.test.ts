import { describe, expect, it } from "vitest";
import { kindText, priceMove, readText } from "./war-board";

describe("Chiến sự (02/01/2027)", () => {
  const row = { id: "wti", label: "Dầu WTI", unit: "USD/thùng", before: { date: "2026-12-31", value: "80" }, value: "84", at: "2027-01-01", live: false, change_pct: "0.0500", reason: null };
  it("says the move, or why there is none", () => {
    expect(priceMove(row)).toBe("+5,00%");
    expect(priceMove({ ...row, change_pct: "-0.0123" })).toBe("−1,23%");
    expect(priceMove({ ...row, change_pct: null, reason: "Chưa có số mới sau 31/12/2026" })).toBe("Chưa có số mới sau 31/12/2026");
  });
  it("marks a headline only one paper carried", () => {
    expect(kindText({ label: "Iran bị tấn công", papers: 4 })).toBe("Iran bị tấn công · 4 báo");
    expect(kindText({ label: "Hormuz và tàu dầu", papers: 1 })).toBe("Hormuz và tàu dầu · mới 1 báo");
  });
  it("says when the papers were last read, and when that is too long ago", () => {
    expect(readText("2027-01-02T16:00:00+07:00", false, [])).toBe("Đọc tin lần cuối 16:00 02/01/2027.");
    expect(readText("2027-01-02T16:00:00+07:00", true, ["NPR"])).toBe("Đọc tin lần cuối 16:00 02/01/2027, đã quá 30 phút: tin mới hơn có thể chưa có ở đây. Không đọc được: NPR.");
    expect(readText(null, true, [])).toBe("Chưa đọc tin lần nào: tác vụ InvestmentAgent-WarNews chưa chạy.");
  });
});
