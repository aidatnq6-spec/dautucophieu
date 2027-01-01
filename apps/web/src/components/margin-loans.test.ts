import { describe, expect, it } from "vitest";
import { marginFalls, marginLead, type MarginView } from "./margin-loans";

const row = { quarter: "2026-09-30", firms: 45, loans: "353900000000000", ratio: "0.9500", change: "0.0080", vnindex: "0.0100" };
const view = (v: Partial<MarginView>): MarginView => ({ reason: null, rows: [row, { ...row, quarter: "2026-06-30" }], waiting: null, record: true, peak: { quarter: "2021-12-31", ratio: "1.3000" }, ...v });

describe("the ratio beside VN-Index's deep falls", () => {
  const fall = (ratio: string | null) => ({ top: "2022-01-06", low: "2022-11-15", fall: "-0.4030", over: true, known: ratio ? { quarter: "2021-09-30", ratio } : null });
  it("tells at which ratios the falls began, and nothing without one", () => {
    expect(marginFalls([fall("1.1895"), fall("0.6141"), fall(null)])).toBe("Chưa thấy tỷ lệ cho vay so với vốn chủ cao báo trước các đợt giảm sâu (đo ngày 01/01/2027): từ năm 2021 có 3 đợt VN-Index giảm từ 15%, bắt đầu khi tỷ lệ đã biết ở mức 0,61 đến 1,19 lần.");
    expect(marginFalls([])).toBeNull();
    expect(marginFalls([fall(null)])).toBeNull();
    expect(marginFalls(undefined)).toBeNull();
  });
});

describe("the lead of the firms' loans", () => {
  it("tells a record in đồng apart from a record against the firms' own money", () => {
    expect(marginLead(view({}))).toBe("Cuối quý 3/2026, 45 công ty chứng khoán cho vay 353,9 nghìn tỷ đồng, cao nhất từ năm 2021. So với vốn chủ của họ là 0,95 lần; mức cao nhất từ năm 2021 là 1,30 lần (quý 4/2021).");
    expect(marginLead(view({ record: false }))).not.toContain("đồng, cao nhất");
    expect(marginLead(view({ peak: { quarter: "2026-09-30", ratio: "0.9500" } }))).toContain("0,95 lần, cũng cao nhất từ năm 2021.");
  });
  it("says so when there is no equity", () => {
    expect(marginLead(view({ rows: [{ ...row, ratio: null }], peak: null }))).toContain("Chưa có vốn chủ để so.");
  });
});
