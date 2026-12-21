import { describe, expect, it } from "vitest";
import { amountText, changeText, columnNames, pctText, periodText, unreadText } from "./segment-note";

describe("Thuyết minh Báo cáo bộ phận (21/12/2026)", () => {
  it("writes amounts and shares the Vietnamese way", () => {
    expect(amountText(1400000)).toBe("1.400.000");
    expect(amountText(-100000)).toBe("-100.000");
    expect(pctText(71.4)).toBe("71,4%");
    expect(pctText(null)).toBe("—");
    expect(changeText(12.5)).toBe("+12,5%");
    expect(changeText(-3.9)).toBe("-3,9%");
  });
  it("names the period of a table", () => {
    expect(periodText("nay")).toBe("Năm nay / cuối năm");
    expect(periodText("truoc")).toBe("Năm trước / đầu năm");
    expect(periodText(null)).toBe("Kỳ không rõ");
  });
  it("numbers the columns when the header could not be split, the last one being Tổng", () => {
    expect(columnNames(["Vận tải", "Tổng"], 2)).toEqual(["Vận tải", "Tổng"]);
    expect(columnNames(null, 3)).toEqual(["Cột 1", "Cột 2", "Tổng"]);
  });
  it("says which rows OCR misread and that they carry no figure", () => {
    expect(unreadText([{ nhan: "Tài sản bộ phận", trang: 37 }])).toBe(
      "Dòng OCR đọc lệch (các mảng không cộng khớp cột Tổng), không lấy số: Tài sản bộ phận (trang 37).");
    expect(unreadText([])).toBeNull();
  });
});
