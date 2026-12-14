import { expect, it } from "vitest";
import { sheetOf, totalText, type Force } from "./five-forces";

const forces: Force[] = [["rivalry", "Cạnh tranh giữa các đối thủ hiện hữu"], ["new_entrants", "Đối thủ tiềm ẩn gia nhập ngành"],
  ["substitutes", "Sản phẩm thay thế"], ["buyers", "Quyền đàm phán của khách hàng"], ["suppliers", "Quyền đàm phán của nhà cung cấp"]]
  .map(([key, label]) => ({ key, label, hint: "", score: 1, reason: "x" }));

it("a full sheet reads its total with the sign and the lesson's band", () => {
  expect(totalText({ forces, total: 3, band: "thap", missing: [] })).toBe("Tổng +3/5 — Áp lực cạnh tranh thấp: ngành tiềm năng đầu tư dài hạn.");
  expect(totalText({ forces, total: -4, band: "khoc_liet", missing: [] })).toBe("Tổng −4/5 — Cạnh tranh khốc liệt: dễ bào mòn lợi nhuận.");
  expect(totalText({ forces, total: 0, band: "trung_binh", missing: [] })).toBe("Tổng 0/5 — Cạnh tranh trung bình.");
});

it("a sheet with forces left blank names them and adds nothing", () => {
  expect(totalText({ forces, total: null, band: null, missing: ["buyers", "suppliers"] }))
    .toBe("Chưa đủ 5 áp lực nên chưa cộng điểm; còn thiếu: quyền đàm phán của khách hàng, quyền đàm phán của nhà cung cấp.");
});

it("a blank score saves as not scored and reasons are trimmed", () => {
  expect(sheetOf([{ key: "rivalry", score: "-1", reason: " nhiều đối thủ " }, { key: "buyers", score: "", reason: "" }]))
    .toEqual({ rivalry: { score: -1, reason: "nhiều đối thủ" }, buyers: { score: null, reason: "" } });
});
