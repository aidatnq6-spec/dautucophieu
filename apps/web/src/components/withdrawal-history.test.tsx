import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { missingText, ranOutText, WithdrawalHistory, type WithdrawalHistoryData } from "./withdrawal-history";

const data: WithdrawalHistoryData = { status: "ok", from: "2000-12", to: "2025-12", starts: { "10": 181, "15": 121, "20": 61 },
  rows: [{ rate: "4", capital: "3000000000", ran_out: { "10": "0.0773", "15": "0.1983", "20": "0.0820" }, worst: { years: "6.7", from: "2007-02" } }],
  own: { rate: "10.00", capital: "1200000000", ran_out: { "10": "0.0000", "15": "0.0040", "20": null }, worst: null } };

describe("Thử mốc tự do bằng lịch sử", () => {
  it("shows the capital, how often it ran out and the worst start, with the owner's own row", () => {
    const html = renderToStaticMarkup(<WithdrawalHistory data={data} spending="10000000" />);
    for (const s of ["4% vốn", "3.000.000.000", "8%", "20%", "hết sau 6,7 năm (bắt đầu cuối 02/2007)", "Vốn hiện có (10,00%)", "không lần nào hết", "10 năm: 181", "chưa gồm cổ tức"])
      expect(html).toContain(s);
  });
  it("never rounds a few failures down to none, and says when the history is too short", () => {
    expect(ranOutText("0.0040")).toBe("dưới 1%");
    expect(ranOutText("0.0000")).toBe("0%");
    expect(ranOutText(null)).toBe("chưa đủ lịch sử");
  });
  it("names what is missing", () => {
    expect(missingText("index_gap", "2002-05")).toBe("lịch sử VN-Index thiếu tháng 05/2002");
    expect(renderToStaticMarkup(<WithdrawalHistory data={{ status: "missing", reason: "no_cpi", missing: null }} spending="1" />)).toContain("chưa có CPI bình quân năm");
  });
});
