import { expect, it } from "vitest";
import { fromDocTitle, kindWord } from "./insider-deals";

const doc = { truoc: 900000, sau: 500000, so_tep: 1, rong: false, doc_luc: null };

it("a line split from a notice of buyers and sellers says so", () => {
  expect(fromDocTitle({ ...doc, tach: true }))
    .toBe("Đọc từ văn bản HOSE; trước 900.000 → sau 500.000 cổ phiếu; tách từ thông báo có nhiều loại giao dịch");
  expect(fromDocTitle(doc)).toBe("Đọc từ văn bản HOSE; trước 900.000 → sau 500.000 cổ phiếu");
});

it("a registration that ended in no trade says so, a missing kind stays a dash", () => {
  expect(kindWord({ kind: null, khong_giao_dich: true })).toEqual(["Đăng ký, không giao dịch", ""]);
  expect(kindWord({ kind: null })).toEqual(["—", ""]);
  expect(kindWord({ kind: "Bán" })).toEqual(["Bán", "bad"]);
});
