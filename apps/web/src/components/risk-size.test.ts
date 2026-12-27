import { describe, expect, it } from "vitest";
import { addText, sizeText } from "./risk-size";

describe("Khối lượng theo mức chịu lỗ", () => {
  it("tells whether adding turns a gain at the level into a loss", () => {
    const held = { quantity: 1000, average_cost: "80000" };
    expect(addText(held, { quantity: 500, price: 100_000 }, "90")).toEqual({ over: false,
      text: "Nếu giá về 90,00: đang nắm 1.000 cổ phiếu thì lời 10.000.000 đ so với giá vốn; sau khi mua thêm 500 thì lời 5.000.000 đ. Muốn cả vị thế không lỗ ở mức này thì mua thêm tối đa 1.000 cổ phiếu (tròn lô 100)." });
    expect(addText(held, { quantity: 1500, price: 100_000 }, "90")).toMatchObject({ over: true, text: expect.stringContaining("thì lỗ 5.000.000 đ") });
    expect(addText(held, { quantity: 500, price: 100_000 }, "75")).toMatchObject({ over: true, text: expect.stringContaining("mua thêm làm khoản lỗ lớn hơn") });
  });
  it("gives whole lots, and says by how much an order is over", () => {
    expect(sizeText(500, 14_500, 5_000_000)).toEqual({ over: true, text: "Chịu lỗ 5.000.000 đ thì tối đa 300 cổ phiếu (tròn lô 100). Lệnh đang nhập 500 cổ phiếu vượt mức này, lỗ hơn 2.250.000 đ." });
    expect(sizeText(300, 14_500, 5_000_000)).toMatchObject({ over: false, text: expect.stringContaining("nằm trong mức này") });
  });
  it("does not round a small limit up to a lot", () => {
    expect(sizeText(100, 14_500, 1_000_000).text).toContain("chưa đủ một lô 100, chỉ được 68 cổ phiếu lẻ");
    expect(sizeText(100, 14_500, 1_000).text).toContain("không mua được cổ phiếu nào");
  });
});
