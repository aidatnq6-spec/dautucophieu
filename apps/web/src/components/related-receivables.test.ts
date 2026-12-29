import { describe, expect, it } from "vitest";
import { costText, dealingLine, findingText, lendingText, lineName } from "./related-receivables";

describe("findingText", () => {
  it("says a named party is no longer named, and the group that may hold it", () => {
    expect(findingText({ kind: "vanished", year: "2020", from_year: "2019", name: "Công ty Alpha", amount: "2820",
      group: { name: "Bên liên quan khác", amount: "2953" } }))
      .toBe("Công ty Alpha (2.820 tỷ năm 2019) không còn được nêu tên năm 2020; có thể đã nằm trong dòng gộp \"Bên liên quan khác\" (2.953 tỷ). "
        + "Đọc thuyết minh năm trước để biết đối tượng và hỏi khoản này đã thu chưa.");
  });
  it("says when a named supplier of prepayments is no longer named", () => {
    expect(findingText({ kind: "vanished", year: "2022", from_year: "2021", name: "Công ty Wang Sea", amount: "300", row_kind: "prepay",
      group: { name: "Các nhà cung cấp khác", amount: "1493" } }))
      .toContain("Công ty Wang Sea (nhà cung cấp được nêu tên trong thuyết minh trả trước) (300 tỷ năm 2021) không còn được nêu tên năm 2022");
  });
  it("names interest piling up unpaid on a loan", () => {
    expect(findingText({ kind: "interest_piling", year: "2021", name: "Công ty Lê Me", before: "149", now: "256", rate: "8%/năm" }))
      .toBe("Công ty Lê Me: lãi cho vay phải thu tăng từ 149 tỷ lên 256 tỷ năm 2021 (lãi suất 8%/năm). Lãi được ghi vào doanh thu tài chính nhưng chưa thu "
        + "được tiền: lợi nhuận \"giấy\", có thể phải trích dự phòng sau này.");
  });
  it("names a balance not collected in its term and an unsecured interest-free one", () => {
    expect(findingText({ kind: "not_collected", year: "2020", name: "Công ty Gamma", before: "500", now: "400", promised: "12 tháng" }))
      .toBe("Công ty Gamma: hứa thu trong 12 tháng, nhưng năm 2020 vẫn còn 400 tỷ (năm trước 500 tỷ).");
    expect(findingText({ kind: "unsecured_free", year: "2020", name: "Công ty Gamma", amount: "400,5".replace(",", ".") }))
      .toBe("Công ty Gamma: phải thu bên liên quan 400,5 tỷ năm 2020, không có bảo đảm và không tính lãi.");
  });
});

describe("giá giao dịch", () => {
  it("names a related loan cheaper than what the company pays to borrow", () => {
    expect(findingText({ kind: "cheap_to_related", year: "2021", name: "Công ty CP Lê Me", amount: "213", rate: "4,8%/năm", cost: "0.0737" }))
      .toBe("Công ty CP Lê Me: cho vay 213 tỷ ở lãi suất 4,8%/năm năm 2021, thấp hơn chi phí vay của chính công ty (7,4%/năm) từ 1 điểm % trở lên. "
        + "Công ty đi vay đắt để cho bên liên quan vay rẻ: một ưu đãi chi phí vốn cho bên đó; hỏi vì sao.");
  });
  it("names long-term related loans charged less than the short-term ones", () => {
    expect(findingText({ kind: "long_below_short", year: "2021", long: [{ name: "Công ty CP Lê Me", rate: "4,8%/năm" }],
      short: [{ name: "Công ty CP Gia súc LP", rate: "8,0% - 8,6%" }, { name: "Công ty B", rate: "8%" }] }))
      .toBe("Năm 2021, khoản cho bên liên quan vay dài hạn lãi thấp hơn mọi khoản ngắn hạn: dài hạn Công ty CP Lê Me 4,8%/năm; "
        + "ngắn hạn Công ty CP Gia súc LP 8,0% - 8,6%, Công ty B 8%. Bình thường cho vay dài hạn lãi cao hơn ngắn hạn.");
  });
  it("says the company's cost of borrowing and how it is worked out, or why there is none", () => {
    expect(costText("2021", { cost: "0.0737", interest: "972", avg_debt: "13195", reason: null }))
      .toBe("Chi phí vay của công ty năm 2021: 7,4%/năm (chi phí lãi vay 972 tỷ / dư nợ vay bình quân đầu và cuối năm 13.195 tỷ; VNDirect).");
    expect(costText("2021", { cost: "0.0076", interest: "100", avg_debt: "13195", reason: "below_floor" }))
      .toBe("Chi phí vay của công ty năm 2021: 0,8%/năm (chi phí lãi vay 100 tỷ / dư nợ vay bình quân đầu và cuối năm 13.195 tỷ; VNDirect), "
        + "dưới 2% nên không so lãi suất: lãi vay có thể đã vốn hóa vào dự án.");
    expect(costText("2021", { cost: null, interest: null, avg_debt: null, reason: "no_prior_year" }))
      .toBe("Chưa tính được chi phí vay của công ty năm 2021: thiếu báo cáo năm trước để lấy dư nợ đầu năm.");
    expect(costText("2021", { cost: null, interest: null, avg_debt: null, reason: "missing" }))
      .toBe("Chưa tính được chi phí vay của công ty năm 2021: VNDirect thiếu chi phí lãi vay hoặc dư nợ vay.");
    expect(costText("2021", { cost: null, interest: null, avg_debt: null, reason: "no_debt" }))
      .toBe("Công ty không có nợ vay năm 2021 nên không so lãi suất.");
    expect(costText("2021", null)).toBe("Chưa có báo cáo năm 2021 của công ty trong kho để tính chi phí vay.");
  });
});

describe("tỷ trọng bên liên quan", () => {
  it("names related lending large against equity, and a part larger than its line", () => {
    expect(findingText({ kind: "related_lending_high", year: "2021", amount: "8760", equity: "4673", share: "1.8746" }))
      .toBe("Năm 2021 cho bên liên quan vay 8.760 tỷ, bằng 187,5% vốn chủ (4.673 tỷ), từ 30% trở lên. Nếu bên vay mất khả năng trả, "
        + "phần trích lập dự phòng đi thẳng vào vốn chủ.");
    expect(findingText({ kind: "over_line", year: "2021", row_kind: "loan", term: "short", related: "6600", line: "6516" }))
      .toBe("Năm 2021, phần bên liên quan của cho vay ngắn hạn (6.600 tỷ) lớn hơn cả dòng đó trên bảng cân đối (6.516 tỷ): nhập sai số, sai loại, "
        + "hoặc khác kỳ với báo cáo năm.");
  });
  it("names the line a part sits in, and says when the source no longer splits the loans line", () => {
    expect(lineName({ row_kind: "loan", term: "long", not_split: false }))
      .toBe("Cho vay dài hạn");
    expect(lineName({ row_kind: "loan", term: "short", not_split: true }))
      .toBe("Cho vay ngắn hạn (từ 2026 VNDirect không tách riêng dòng này, Thông tư 99)");
  });
  it("says related lending against equity, or why there is no share", () => {
    expect(lendingText({ amount: "8760", equity: "4673", share: "1.8746" })).toBe("Cho bên liên quan vay 8.760 tỷ, bằng 187,5% vốn chủ (4.673 tỷ).");
    expect(lendingText({ amount: "1000", equity: "-5", share: null })).toBe("Cho bên liên quan vay 1.000 tỷ; vốn chủ âm (-5 tỷ) nên không tính tỷ lệ.");
    expect(lendingText({ amount: "300", equity: null, share: null })).toBe("Cho bên liên quan vay 300 tỷ; chưa có vốn chủ của năm này trong kho.");
  });
});

describe("giao dịch trong năm", () => {
  it("names selling to or buying from related parties from 10%", () => {
    expect(findingText({ kind: "related_trade_high", year: "2021", type: "sale", amount: "390", base: "2097", share: "0.186" }))
      .toBe("Năm 2021 bán cho bên liên quan 390 tỷ, bằng 18,6% doanh thu thuần (2.097 tỷ), từ 10% trở lên. Hỏi giá bán có theo giá thị trường không: "
        + "giá nâng lên hay hạ xuống là cách chuyển lợi nhuận giữa các công ty.");
    expect(findingText({ kind: "related_trade_high", year: "2021", type: "purchase", amount: "220", base: "1590", share: "0.1384" }))
      .toBe("Năm 2021 mua từ bên liên quan 220 tỷ, bằng 13,8% giá vốn hàng bán (1.590 tỷ), từ 10% trở lên. Hỏi giá mua có theo giá thị trường không: "
        + "giá nâng lên hay hạ xuống là cách chuyển lợi nhuận giữa các công ty.");
  });
  it("sets a dealing against its line, or says the line is missing", () => {
    expect(dealingLine("lend", { amount: "1131", base: "2911", share: "0.3885" }))
      .toBe("Cho bên liên quan vay, cho mượn 1.131 tỷ, bằng 38,9% tiền chi cho vay trong năm (2.911 tỷ).");
    expect(dealingLine("interest", { amount: "378", base: "735", share: "0.5143" }))
      .toBe("Lãi cho bên liên quan vay 378 tỷ (theo Doanh thu tài chính theo loại), bằng 51,4% doanh thu tài chính (735 tỷ).");
    expect(dealingLine("sale", { amount: "200", base: null, share: null }))
      .toBe("Bán cho bên liên quan 200 tỷ; chưa có doanh thu thuần của năm này trong kho.");
  });
});
