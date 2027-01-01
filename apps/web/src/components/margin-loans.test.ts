import { describe, expect, it } from "vitest";
import { marginLead, type MarginView } from "./margin-loans";

const row = { quarter: "2026-09-30", firms: 45, loans: "353900000000000", ratio: "0.9500", change: "0.0080", vnindex: "0.0100" };
const view = (v: Partial<MarginView>): MarginView => ({ reason: null, rows: [row, { ...row, quarter: "2026-06-30" }], waiting: null, record: true, peak: { quarter: "2021-12-31", ratio: "1.3000" }, ...v });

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
