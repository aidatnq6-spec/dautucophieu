import { describe, expect, it } from "vitest";
import { billionText, gapText, summaryText } from "./balance-summary";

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
  it("sums up the year's sources and uses, naming what was not read", () => {
    const y = { nam: "2025", so_voi: "2024", su_dung: [], nguon: [], tong_su_dung: null, tong_nguon: null, thieu: ["Phải trả người bán ngắn hạn"],
      tong_hop: { von_luu_dong: 0, cong_suat: 100e9, no_vay: 30e9, chiem_dung: null, loi_nhuan_giu_lai: 50e9, gop_von: -2e9 } };
    expect(summaryText(y)).toBe("2025 so với 2024: vốn lưu động 0 tỷ, tài sản dài hạn +100 tỷ; tài trợ: nợ vay +30 tỷ, lợi nhuận giữ lại +50 tỷ, "
      + "góp vốn và thặng dư -2,0 tỷ; thiếu số: chiếm dụng (phải trả người bán, người mua trả trước).");
  });
  it("uses a bank's own names when they come with the year", () => {
    const y = { nam: "2025", so_voi: "2024", su_dung: [], nguon: [], tong_su_dung: 0, tong_nguon: 0, thieu: [],
      tong_hop: { cho_vay: 200e9, tien_gui: 180e9 },
      tong_hop_nhan: [["cho_vay", "cho vay khách hàng", "dung"], ["tien_gui", "tiền gửi khách hàng", "tai_tro"]] as [string, string, "dung" | "tai_tro"][] };
    expect(summaryText(y)).toBe("2025 so với 2024: cho vay khách hàng +200 tỷ; tài trợ: tiền gửi khách hàng +180 tỷ.");
  });
});
