import { describe, expect, it } from "vitest";
import { addText, neededText, RATIO_RECORD, ratioText, sizeText, splitText } from "./risk-size";

describe("Khối lượng theo mức chịu lỗ", () => {
  it("tells whether adding turns a gain at the level into a loss", () => {
    const held = { quantity: 1000, average_cost: "80000" };
    expect(addText(held, { quantity: 500, price: 100_000 }, "90")).toEqual({ over: false,
      text: "Nếu giá về 90,00: đang nắm 1.000 cổ phiếu thì lời 10.000.000 đ so với giá vốn; sau khi mua thêm 500 thì lời 5.000.000 đ. Muốn cả vị thế không lỗ ở mức này thì mua thêm tối đa 1.000 cổ phiếu (tròn lô 100)." });
    expect(addText(held, { quantity: 1500, price: 100_000 }, "90")).toMatchObject({ over: true, text: expect.stringContaining("thì lỗ 5.000.000 đ") });
    expect(addText(held, { quantity: 500, price: 100_000 }, "75")).toMatchObject({ over: true, text: expect.stringContaining("mua thêm làm khoản lỗ lớn hơn") });
  });
  it("gives whole lots, and says by how much an order is over", () => {
    expect(sizeText(500, 14_500, 5_000_000)).toEqual({ over: true, text: "Chịu lỗ 5.000.000 đ thì tối đa 300 cổ phiếu (tròn lô 100). Lệnh đang nhập 500 cổ phiếu vượt mức chịu lỗ 2.250.000 đ." });
    expect(sizeText(300, 14_500, 5_000_000)).toMatchObject({ over: false, text: expect.stringContaining("nằm trong mức này") });
  });
  it("tells the ratio of a target, and that a high one is reached less often", () => {
    expect(ratioText("Đỉnh cũ", "112.00", 100_000, "94")).toBe("Đỉnh cũ 112,00: lời 12,0%, lỗ 6,0%, tỷ lệ 2,0:1.");
    expect(ratioText("Đỉnh cũ", "99.00", 100_000, "94")).toBe("Đỉnh cũ 99,00: không cao hơn giá nhập.");
    expect(RATIO_RECORD).toMatch(/70%.*40%.*32%.*21%/);
  });
  it("sets the wins a ratio asks for beside what was measured, for the old high only", () => {
    expect(neededText("Đỉnh cũ", "112.00", 100_000, "94")).toBe("Muốn hòa vốn (chưa tính phí, thuế) cần thắng ít nhất 34% số lần. Đã đo: lệnh có tỷ lệ như vậy tới đỉnh cũ trước ở 32% số lần.");
    expect(neededText("Biên độ sóng trước", "118.00", 100_000, "94")).toBe("Muốn hòa vốn (chưa tính phí, thuế) cần thắng ít nhất 25% số lần.");
    expect(neededText("Đỉnh cũ", "99.00", 100_000, "94")).toBeNull();
  });
  it("sets the nearest measured distances beside the owner's own target, or says there are none", () => {
    expect(neededText("Tự nhập", "115.00", 100_000, "93")).toBe("Muốn hòa vốn (chưa tính phí, thuế) cần thắng ít nhất 32% số lần. "
      + "Đã đo ở khoảng cách gần nhất (lời 15%, lỗ 7%), mua ở phiên bất kỳ: 38% số lần tới mốc lời trước, 56% chạm dừng lỗ trước, còn lại chưa chạm mức nào sau 120 phiên.");
    expect(neededText("Tự nhập", "101.00", 100_000, "93")).toBe("Muốn hòa vốn (chưa tính phí, thuế) cần thắng ít nhất 88% số lần. Chưa đo khoảng cách này: chỉ đo mốc lời từ 5% đến 50%, dừng lỗ từ 3% đến 20%.");
  });
  it("tells both parts of a split order, the loss of both and of the first alone", () => {
    expect(splitText(5_000_000, 60_000, "63", "55", "50", 500)).toEqual({ over: true, text: "Phần 1 tối đa 300 cổ phiếu ở 60,00, phần 2 tối đa 300 cổ phiếu ở 63,00 (tròn lô 100); giá vốn trung bình 61,50. "
      + "Giá về 55,00: mua đủ hai phần lỗ 3.900.000 đ, chỉ mới mua phần 1 lỗ 1.500.000 đ. Lệnh đang nhập 500 cổ phiếu nhiều hơn phần 1." });
    expect(splitText(5_000_000, 60_000, "63", "55", "50", 300)).toMatchObject({ over: false, text: expect.not.stringContaining("Lệnh đang nhập") });
    expect(splitText(1_000_000, 60_000, "63", "55", "50", 100).text).toBe("Mức chịu lỗ 1.000.000 đ chưa đủ chia thành hai phần, mỗi phần ít nhất một lô 100.");
    expect(splitText(5_000_000, 60_000, "55", "55", "50", 100).text).toBe("Giá phần 2 phải cao hơn mức dừng lỗ 55,00.");
    expect(splitText(5_000_000, 60_000, "63", "55", "100", 100).text).toBe("Phần 1 phải từ 1% đến 99% số cổ phiếu.");
  });
  it("does not round a small limit up to a lot", () => {
    expect(sizeText(100, 14_500, 1_000_000).text).toContain("chưa đủ một lô 100, chỉ được 68 cổ phiếu lẻ");
    expect(sizeText(100, 14_500, 1_000).text).toContain("không mua được cổ phiếu nào");
  });
});
