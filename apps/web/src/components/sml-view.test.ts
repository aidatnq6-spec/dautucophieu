import { describe, expect, it } from "vitest";
import { kindText, smlRows, smlSummary, type Sml, type SmlRow } from "./sml-view";

const row = (symbol: string, beta: string | null, loi_suat: string | null, ky_vong: string | null, alpha: string | null, ly_do: string | null = null): SmlRow =>
  ({ symbol, beta, loai: beta === null ? null : Number(beta) < 1 ? "phong_thu" : Number(beta) > 1 ? "tan_cong" : "bang_thi_truong", loi_suat, ky_vong, alpha,
    tren_duong: alpha === null ? null : Number(alpha) > 0, ly_do });
const board: Sml = { phien: 250, rf: { value: "0.0445", date: "2026-12-18" }, rm: "-0.0016", tu_ngay: "2025-12-15", den_ngay: "2026-12-18", ly_do: null, luu_y: "…",
  rows: [row("AAA", "1.2000", "0.3000", "-0.0108", "0.3108"), row("BBB", "0.8000", "-0.1000", "0.0353", "-0.1353"),
    row("CCC", "0.9000", null, null, null, "Giá của mã dừng ở 2026-10-26, VN-Index đến 2026-12-18")] };

describe("Đường SML (CGBA buổi 6, 19/12/2026)", () => {
  it("sums up the line and how many tickers sit above it", () => {
    expect(smlSummary(board)).toBe("VN-Index 250 phiên (15/12/2025 → 18/12/2026): −0,16%; Rf 4,45% (TPCP 10 năm, 18/12/2026). "
      + "1 mã nằm trên đường SML (alpha dương), 1 mã dưới, 1 mã chưa tính được; 2 mã phòng thủ (β < 1), 1 mã tấn công (β > 1).");
    expect(smlSummary({ ...board, ly_do: "Chưa có lợi suất trái phiếu Chính phủ 10 năm", rows: [] })).toBe("Chưa vẽ được: Chưa có lợi suất trái phiếu Chính phủ 10 năm.");
  });
  it("orders the table by alpha with the missing ones last", () => {
    expect(smlRows(board).map((r) => r.symbol)).toEqual(["AAA", "BBB", "CCC"]);
    expect(smlRows({ ...board, rows: [...board.rows].reverse() }).map((r) => r.symbol)).toEqual(["AAA", "BBB", "CCC"]);
  });
  it("names each kind", () => {
    expect(kindText("phong_thu")).toBe("Phòng thủ");
    expect(kindText("tan_cong")).toBe("Tấn công");
    expect(kindText("bang_thi_truong")).toBe("Như thị trường");
    expect(kindText(null)).toBe("—");
  });
});
