import { describe, expect, it } from "vitest";
import { cellText, monthText, readingText, unitText } from "./customs-trade";

describe("Xuất nhập khẩu theo tháng (Hải quan)", () => {
  it("shows a value in millions of USD, tonnes in thousands and a price per tonne, from the stored string", () => {
    expect(cellText("3181662116", "USD")).toBe("3.181,7");
    expect(cellText("35673408", "USD")).toBe("35,7");
    expect(cellText("149763", "tấn")).toBe("149,8");
    expect(cellText("1577.07", "USD/tấn")).toBe("1.577");
    expect(unitText("USD")).toBe("triệu USD");
    expect(unitText("tấn")).toBe("nghìn tấn");
    expect(unitText("USD/tấn")).toBe("USD/tấn");
  });
  it("reads a month the series lacks as blank, never zero", () => {
    expect(cellText(null, "USD")).toBe("—");
  });
  it("names the month and signs the three-month change", () => {
    expect(monthText("2026-11-30")).toBe("11/2026");
    expect(readingText({ thay_doi: "-0.1058", tu: "2025-09-30", den: "2026-11-30" })).toBe("−10,5%");
    expect(readingText({ thay_doi: "0.2179", tu: "2025-09-30", den: "2026-11-30" })).toBe("+21,7%");
    expect(readingText({ thay_doi: "0", tu: "2025-09-30", den: "2026-11-30" })).toBe("0,0%");
  });
});
