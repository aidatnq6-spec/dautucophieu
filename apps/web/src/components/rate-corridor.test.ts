import { describe, expect, it } from "vitest";
import { rateText, termText } from "./rate-corridor";

describe("Hành lang lãi suất điều hành (MAI buổi 3, 19/12/2026)", () => {
  it("gives a policy rate with its decision, and says when NHNN's date is before it", () => {
    const r = { value: "4.75", decision: "11/QĐ-NHNN ngày 16/06/2025", decided: "2025-06-16", applied: "2025-06-19", ngay_lech: false };
    expect(rateText(r)).toBe("4,75% (11/QĐ-NHNN ngày 16/06/2025, áp dụng từ 19/06/2025)");
    expect(rateText({ ...r, applied: "2025-03-19", ngay_lech: true })).toContain("NHNN ghi ngày áp dụng 19/03/2025, sớm hơn ngày quyết định");
  });
  it("places a term against the ceiling and counts its sessions above it", () => {
    const t = { ky_han: "1 tháng", ngay: "2026-12-17", lai_suat: "7", chenh: "2.5", so_phien: 55, so_phien_vuot: 50 };
    expect(termText(t)).toBe("1 tháng: 7,00% ngày 17/12/2026, vượt trần 2,50 điểm; vượt trần 50/55 phiên đã lưu.");
    expect(termText({ ...t, chenh: "-2.5" })).toContain("thấp hơn trần 2,50 điểm");
    expect(termText({ ...t, chenh: "0" })).toContain("bằng trần");
  });
});
