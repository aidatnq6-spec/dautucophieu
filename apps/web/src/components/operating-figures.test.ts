import { describe, expect, it } from "vitest";
import { applyProposal, fillValues, nameProblem, parseSeries, slugify, stackTop, suggestionState, windowed } from "./operating-figures";

it("a group's id comes from its Vietnamese name without accents", () => {
  expect(slugify("Sản lượng bán theo sản phẩm")).toBe("san-luong-ban-theo-san-pham");
  expect(slugify("Thị phần (%) — HRC/Thép XD")).toBe("thi-phan-hrc-thep-xd");
  expect(slugify("Đường Ống")).toBe("duong-ong");
});

it("lines are typed comma-separated, trimmed, empty ones dropped", () => {
  expect(parseSeries(" Thép XD, HRC ,, Ống thép ")).toEqual(["Thép XD", "HRC", "Ống thép"]);
});

it("the chart's top is the largest total of a stacked group or the largest value of a line group", () => {
  const rows: { values: Record<string, string>; total: string | null }[] = [{ values: { A: "10", B: "5" }, total: "15" }, { values: { A: "12" }, total: null }];
  expect(stackTop(rows, "stack")).toBe(15);
  expect(stackTop(rows, "line")).toBe(12);
  expect(stackTop([], "stack")).toBe(0);
});

it("a PDF proposal fills each line with its first candidate and the link with the pages as the source", () => {
  const proposal = { url: "https://hoaphat.com.vn/bt.pdf", values: { "Thép XD": [{ value: "412300", page: 1, text: "…" }, { value: "18", page: 1, text: "…" }],
    HRC: [{ value: "512000", page: 2, text: "…" }] }, missing: ["Tôn mạ"], warnings: [] };
  expect(applyProposal(proposal)).toEqual({ values: { "Thép XD": "412300", HRC: "512000" }, source: "https://hoaphat.com.vn/bt.pdf (trang 1, 2)" });
});

describe("windowed", () => {
  it("keeps the latest periods, or every period for Tất cả", () => {
    expect(windowed([1, 2, 3, 4], 2)).toEqual([3, 4]);
    expect(windowed([1, 2, 3, 4], 0)).toEqual([1, 2, 3, 4]);
    expect(windowed([1], 12)).toEqual([1]);
  });
});

describe("Gợi ý nhập Số liệu vận hành từ Báo cáo bộ phận (21/12/2026)", () => {
  const s = { nhom_id: "doanh-thu-theo-mang", ten: "Doanh thu theo mảng", don_vi: "VND", series: ["Vận tải", "Loại trừ"],
    ky: [{ ky: "2025", values: { "Vận tải": "900", "Loại trừ": "-100" }, tong: "800", nguon: "BCTC năm 2025, trang 3" },
      { ky: "2024", values: { "Vận tải": "700", "Loại trừ": "-50" }, tong: "650", nguon: "BCTC năm 2025, trang 3 (năm trước)" }] };
  it("offers the group until it is made, then the years not saved yet", () => {
    expect(suggestionState(s, [])).toEqual({ exists: false, periods: ["2025", "2024"] });
    expect(suggestionState(s, [{ id: "doanh-thu-theo-mang", periods: ["2024"] }])).toEqual({ exists: true, periods: ["2025"] });
  });
  it("the group id is the one the page would make from the name", () => {
    expect(slugify(s.ten)).toBe(s.nhom_id);
  });
});

describe("Cho gợi ý cả khi không tách được tên cột (21/12/2026)", () => {
  const p = { ky: "2025", values: { "Cột 1": "300", "Cột 2": "-20" }, tong: "280", nguon: "BCTC năm 2025, trang 3" };
  it("the owner's names take the figures in the table's column order", () => {
    expect(fillValues(["Bất động sản", "Loại trừ"], ["Cột 1", "Cột 2"], p)).toEqual({ "Bất động sản": "300", "Loại trừ": "-20" });
    expect(fillValues(["Cột 2"], ["Cột 1", "Cột 2"], p)).toEqual({ "Cột 2": "-20" });  // a group with other lines: by name
  });
  it("every line needs its own name of at most 40 characters", () => {
    expect(nameProblem(["Bất động sản", ""])).toBe("Đặt tên cho mọi cột.");
    expect(nameProblem(["A", "A"])).toBe("Tên các dòng phải khác nhau.");
    expect(nameProblem(["x".repeat(41)])).toBe("Mỗi tên tối đa 40 ký tự.");
    expect(nameProblem(["Bất động sản", "Loại trừ"])).toBeNull();
  });
});
