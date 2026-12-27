import { describe, expect, it } from "vitest";
import { sizeText } from "./risk-size";

describe("Khối lượng theo mức chịu lỗ", () => {
  it("gives whole lots, and says by how much an order is over", () => {
    expect(sizeText(500, 14_500, 5_000_000)).toEqual({ over: true, text: "Chịu lỗ 5.000.000 đ thì tối đa 300 cổ phiếu (tròn lô 100). Lệnh đang nhập 500 cổ phiếu vượt mức này, lỗ hơn 2.250.000 đ." });
    expect(sizeText(300, 14_500, 5_000_000)).toMatchObject({ over: false, text: expect.stringContaining("nằm trong mức này") });
  });
  it("does not round a small limit up to a lot", () => {
    expect(sizeText(100, 14_500, 1_000_000).text).toContain("chưa đủ một lô 100, chỉ được 68 cổ phiếu lẻ");
    expect(sizeText(100, 14_500, 1_000).text).toContain("không mua được cổ phiếu nào");
  });
});
