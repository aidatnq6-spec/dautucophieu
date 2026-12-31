import { expect, it } from "vitest";
import { fromDocTitle, kindWord, volume } from "./insider-deals";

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

it("a holding the document only expects is never shown as held", () => {
  expect(fromDocTitle({ ...doc, truoc: 1000, sau: null, du_kien: true, sau_du_kien: 1500 }))
    .toBe("Đọc từ văn bản HOSE; trước 1.000 cổ phiếu, dự kiến nắm giữ 1.500 cổ phiếu (văn bản chưa ghi số thực tế)");
  expect(fromDocTitle({ ...doc, truoc: null, sau: null, so_tep: 3, du_kien: true, sau_du_kien: null }))
    .toBe("Đọc từ văn bản HOSE (3 tệp, cộng lại); số nắm giữ sau trong văn bản chỉ là dự kiến");
  expect(kindWord({ kind: "Thực hiện quyền mua" })).toEqual(["Thực hiện quyền mua", ""]);
});

it("rights sold are counted in rights and are not a sale of shares", () => {
  expect(kindWord({ kind: "Bán quyền mua" })).toEqual(["Bán quyền mua", ""]);
  expect(kindWord({ kind: "Đăng kí bán quyền mua" })).toEqual(["Đăng ký bán quyền mua", ""]);
  expect(volume({ kind: "Bán quyền mua", shares: 93000 })).toBe("93.000 quyền");
  expect(volume({ kind: "Bán", shares: 93000 })).toBe("93.000");
  expect(volume({ kind: null, shares: null })).toBe("—");
});
