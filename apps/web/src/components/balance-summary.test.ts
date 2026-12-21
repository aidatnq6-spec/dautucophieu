import { describe, expect, it } from "vitest";
import { billionText, gapText } from "./balance-summary";

describe("Bảng cân đối rút gọn (21/12/2026)", () => {
  it("shows đồng as tỷ đồng, a small line with one decimal", () => {
    expect(billionText(55049061537061)).toBe("55.049");
    expect(billionText(3500000000)).toBe("3,5");
    expect(billionText(0)).toBe("0");
    expect(billionText(null)).toBe("—");
  });
  it("names the years the source does not balance", () => {
    expect(gapText([])).toBeNull();
    expect(gapText([{ nam: "2025", so: 100000000000 }])).toBe("Số nguồn không cân (tổng tài sản − tổng nguồn vốn), giữ nguyên không sửa: năm 2025 lệch 100 tỷ.");
  });
});
