import { describe, expect, it } from "vitest";
import { contributions, totalText } from "./cpi-basket";

const basket = [{ id: "thuc_pham", quyen_so: "22.32" }, { id: "giao_thong", quyen_so: "9.98" }, { id: "nha_o", quyen_so: "22.7" }];

describe("contributions", () => {
  it("multiplies each assumed change by the group's weight and adds only the groups typed", () => {
    const r = contributions(basket, { thuc_pham: "5", giao_thong: "-10,5", nha_o: " " });
    expect(r.rows).toEqual({ thuc_pham: "1.1160", giao_thong: "-1.0479" });
    expect(r).toMatchObject({ total: "0.0681", covered: "32.30", invalid: [] });
  });
  it("has no total before anything is typed: blank is not zero", () => {
    expect(contributions(basket, {})).toEqual({ rows: {}, total: null, covered: "0.00", invalid: [] });
    expect(contributions(basket, { nha_o: "0" })).toMatchObject({ rows: { nha_o: "0.0000" }, total: "0.0000", covered: "22.70" });
  });
  it("leaves out what is not a percentage from -100 to 1000 with two decimals, and names it", () => {
    expect(contributions(basket, { thuc_pham: "abc", giao_thong: "1,234", nha_o: "-101" }))
      .toEqual({ rows: {}, total: null, covered: "0.00", invalid: ["thuc_pham", "giao_thong", "nha_o"] });
  });
});

describe("totalText", () => {
  it("says how much of the basket the sum stands for", () => {
    expect(totalText({ rows: {}, total: "0.0681", covered: "32.30", invalid: [] }))
      .toBe("Các nhóm đã nhập đóng góp +0,07 điểm % vào CPI. Mới nhập 32,30% rổ hàng; các nhóm còn lại chưa tính, nên đây chưa phải CPI chung.");
    expect(totalText({ rows: {}, total: "-1.0479", covered: "100.00", invalid: [] })).toBe("Theo giả định của bạn, CPI chung thay đổi −1,05% (đủ 100% rổ hàng).");
    expect(totalText({ rows: {}, total: null, covered: "0.00", invalid: [] })).toBe("Chưa nhập mức tăng nào.");
  });
});
