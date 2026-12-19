import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { SmlChart, sectorOptions, findStatus, parseTickers, filterSml, kindText, niceTicks, placeLabels, smlRows, smlSummary, type Sml, type SmlRow } from "./sml-view";

const row = (symbol: string, beta: string | null, loi_suat: string | null, ky_vong: string | null, alpha: string | null, ly_do: string | null = null): SmlRow =>
  ({ symbol, beta, loai: beta === null ? null : Number(beta) < 1 ? "phong_thu" : Number(beta) > 1 ? "tan_cong" : "bang_thi_truong", loi_suat, ky_vong, alpha,
    tren_duong: alpha === null ? null : Number(alpha) > 0, ly_do, held: symbol === "BBB" });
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

describe("SML dễ nhìn và lọc (19/12/2026)", () => {
  it("filters by held tickers and by kind", () => {
    expect(filterSml(board.rows, { held: false, kind: "all", sector: "all" }).map((r) => r.symbol)).toEqual(["AAA", "BBB", "CCC"]);
    expect(filterSml(board.rows, { held: true, kind: "all", sector: "all" }).map((r) => r.symbol)).toEqual(["BBB"]);
    expect(filterSml(board.rows, { held: false, kind: "tan_cong", sector: "all" }).map((r) => r.symbol)).toEqual(["AAA"]);
    expect(filterSml(board.rows, { held: false, kind: "phong_thu", sector: "all" }).map((r) => r.symbol)).toEqual(["BBB", "CCC"]);
    expect(filterSml(board.rows, { held: true, kind: "tan_cong", sector: "all" })).toEqual([]);
  });
  it("rounds the axis to whole steps around the data", () => {
    expect(niceTicks(-0.76, 0.7)).toEqual({ lo: -0.8, hi: 0.8, ticks: [-0.8, -0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6, 0.8] });
    expect(niceTicks(-0.03, 0.12)).toEqual({ lo: -0.05, hi: 0.15, ticks: [-0.05, 0, 0.05, 0.1, 0.15] });
  });
  it("labels the points furthest from the line first and drops a label that would overlap", () => {
    const pts = [{ id: "AAA", x: 100, y: 100, priority: 0.1 }, { id: "BBB", x: 104, y: 103, priority: 0.5 }, { id: "CCC", x: 300, y: 100, priority: 0.01 }];
    expect([...placeLabels(pts)].sort()).toEqual(["BBB", "CCC"]);
  });
});

it("keeps a label off another ticker's dot and off the VN-Index mark", () => {
  expect([...placeLabels([{ id: "AAA", x: 100, y: 100, priority: 1 }, { id: "BBB", x: 120, y: 100, priority: 0.1 }])]).toEqual(["BBB"]);
  expect([...placeLabels([{ id: "AAA", x: 100, y: 100, priority: 1 }], [{ x: 115, y: 100 }])]).toEqual([]);
});

it("names both axes: beta across, the 250-session return up the side", () => {
  const html = renderToStaticMarkup(<SmlChart b={board} rows={board.rows} />);
  expect(html).toContain("Lợi suất 250 phiên (giá đã điều chỉnh)");
  expect(html).toContain("Beta 250 phiên");
});

describe("Ưu tiên nhãn mã đang tìm (19/12/2026)", () => {
  it("reads the tickers typed, any case and separator, once each", () => {
    expect(parseTickers(" hdb, TPB vpb;hdb ")).toEqual(["HDB", "TPB", "VPB"]);
    expect(parseTickers("")).toEqual([]);
  });
  it("always labels a ticker searched for, even over a dot or another label", () => {
    const pts = [{ id: "AAA", x: 100, y: 100, priority: 1 }, { id: "BBB", x: 104, y: 103, priority: 0.01 }];
    expect([...placeLabels(pts, [], new Set(["BBB"]))].sort()).toEqual(["BBB"]);  // AAA's label would sit on BBB's: AAA gives way
    expect([...placeLabels(pts, [{ x: 115, y: 103 }], new Set(["BBB"]))]).toEqual(["BBB"]);
  });
  it("says which searched tickers are on the chart and which are not", () => {
    expect(findStatus(["AAA", "CCC", "ZZZ"], board.rows)).toBe("Đang làm nổi bật: AAA. Không có trên hình: CCC (Giá của mã dừng ở 2026-10-26, VN-Index đến 2026-12-18), ZZZ (không có trong danh sách theo dõi).");
    expect(findStatus([], board.rows)).toBeNull();
  });
  it("draws a searched ticker's label in bold and dims the other dots", () => {
    const html = renderToStaticMarkup(<SmlChart b={board} rows={board.rows} pinned={new Set(["BBB"])} />);
    expect(html).toMatch(/font-weight:700[^>]*>BBB</);
    expect(html).toContain('fill-opacity="0.25"');
  });
});

describe("Lọc theo ngành (19/12/2026)", () => {
  const rows = [{ ...board.rows[0], nganh: "Ngân hàng" }, { ...board.rows[1], nganh: "Ngân hàng" }, { ...board.rows[2], nganh: "Bất động sản" },
    { ...board.rows[2], symbol: "DDD", nganh: null }];
  it("lists each sector with its count, largest first, and the tickers without one last", () => {
    expect(sectorOptions(rows)).toEqual([{ name: "Ngân hàng", count: 2 }, { name: "Bất động sản", count: 1 }, { name: "(chưa có ngành)", count: 1 }]);
  });
  it("keeps one sector, together with the other filters", () => {
    expect(filterSml(rows, { held: false, kind: "all", sector: "Ngân hàng" }).map((r) => r.symbol)).toEqual(["AAA", "BBB"]);
    expect(filterSml(rows, { held: false, kind: "tan_cong", sector: "Ngân hàng" }).map((r) => r.symbol)).toEqual(["AAA"]);
    expect(filterSml(rows, { held: false, kind: "all", sector: "(chưa có ngành)" }).map((r) => r.symbol)).toEqual(["DDD"]);
  });
});
