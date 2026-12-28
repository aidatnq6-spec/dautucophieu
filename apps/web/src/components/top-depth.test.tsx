import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { type Top, TopBeforeBuy, TopDepth, topNotes, topShort, topSummary, topText } from "./top-depth";

const top: Top = { on: "2026-09-10", price: 50, known_on: "2026-10-01", known_price: 44.5, low: 40.05, low_on: "2026-11-02", fell: -0.1, ago: 60, bar: "2026-12-25", close: 42, away: -0.16, rsi: 83, group: "80" };
const plain = (node: React.ReactElement) => renderToStaticMarkup(node).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
const chart = (data: Parameters<typeof topNotes>[0], failed = false) => plain(<TopDepth top={{ data, failed }} />);

describe("Nhịp giảm từ đỉnh", () => {
  it("names the high, the day the price was 10% under it, and the deepest close since", () => {
    expect(topText(top)).toBe("Đỉnh gần nhất 50,00 (10/09/2026), RSI tháng quanh đỉnh 83. Giá đóng cửa đã thấp hơn đỉnh từ 10% kể từ 01/10/2026. Từ giá 44,50 hôm đó đã giảm thêm sâu nhất 10,0% (40,05, 02/11/2026).");
    expect(topText({ ...top, fell: 0 })).toContain("Từ giá 44,50 hôm đó chưa giảm thêm.");
  });
  it("tells the same in a few words", () => {
    expect([topSummary(top), topSummary({ ...top, fell: 0 })]).toEqual(["Đỉnh 50,00 · đã giảm thêm sâu nhất 10,0%", "Đỉnh 50,00 · chưa giảm thêm"]);
  });
  it("tells the depth of its own group, and the record says it is no forecast against VN-Index", () => {
    expect(topShort(top)).toBe("RSI tháng từ 80: 70% số đỉnh giảm thêm từ 20% trong 250 phiên");
    expect(topShort({ ...top, rsi: 41, group: "under60" })).toBe("RSI tháng dưới 60: 42% số đỉnh giảm thêm từ 20% trong 250 phiên");
    const notes = plain(<>{topNotes({ symbol: "FPT", kept: true, top })}</>);
    expect(notes).toContain("không nhóm nào khác ngày thường rõ");
    expect(notes).toContain("chỉ ở sát ranh giới");
    expect(notes).toMatch(/dưới 60 1\.069 16% 42%/);  // the count and the half are kept in the table
  });
  it("says why there is nothing, and stays out of the buy check then", () => {
    expect(chart({ symbol: "FPT", kept: true, top: null })).toContain("Không có đỉnh nào để nêu");
    expect(chart({ symbol: "FPT", kept: false, top: null })).toContain("Kho giá dài hạn chưa có mã này");
    expect(chart(null, true)).toContain("Chưa tính được");
    expect([topNotes({ symbol: "FPT", kept: true, top: null }), renderToStaticMarkup(<TopBeforeBuy top={null} />), renderToStaticMarkup(<TopBeforeBuy />)]).toEqual([null, "", ""]);
    expect(plain(<TopBeforeBuy top={top} />)).toContain("Số đo của nhịp giảm từ đỉnh");
  });
});
