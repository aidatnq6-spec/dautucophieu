import { describe, expect, it } from "vitest";
import { bySource } from "./source-status";

describe("bySource", () => {
  it("gathers failing items under their source with the longest run and earliest start", () => {
    const f = (key: string, source: string, label: string, fails: number, since: string) => ({ key, source, label, fails, since, error: "ConnectError",
      error_text: "lỗi kết nối (ConnectError)", alerted: false });
    expect(bySource([f("a", "Cục Thống kê", "Bán lẻ", 3, "2026-11-16T00:36:00+00:00"), f("b", "Cục Thống kê", "FDI", 2, "2026-11-16T01:00:00+00:00"),
      f("c", "FRED", "SOFR", 1, "2026-11-16T02:00:00+00:00")]))
      .toEqual([{ source: "Cục Thống kê", labels: ["Bán lẻ", "FDI"], fails: 3, since: "2026-11-16T00:36:00+00:00", errors: ["lỗi kết nối (ConnectError)"] },
        { source: "FRED", labels: ["SOFR"], fails: 1, since: "2026-11-16T02:00:00+00:00", errors: ["lỗi kết nối (ConnectError)"] }]);
  });
  it("keeps every distinct reason of one source, as Hải quan can fail one row and be stale on others (owner, 21/12/2026)", () => {
    const f = (key: string, error_text: string) => ({ key, source: "Cục Hải quan (customs.gov.vn)", label: key, fails: 3, since: "2026-12-21T00:00:00+00:00",
      error: "x", error_text, alerted: true });
    expect(bySource([f("a", "bảng của Hải quan không còn dòng mặt hàng này (customs_row_missing)"), f("b", "Hải quan chưa có bảng tháng mới quá 75 ngày (customs_stale)"),
      f("c", "Hải quan chưa có bảng tháng mới quá 75 ngày (customs_stale)")])[0].errors)
      .toEqual(["bảng của Hải quan không còn dòng mặt hàng này (customs_row_missing)", "Hải quan chưa có bảng tháng mới quá 75 ngày (customs_stale)"]);
  });
});
