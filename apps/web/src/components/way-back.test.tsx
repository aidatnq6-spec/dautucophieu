import { describe, expect, it } from "vitest";
import { type WayBack, backRecord, backSummary, backText, pastText } from "./way-back";

const now = (more: Partial<WayBack> = {}): WayBack => ({ top: { t: "2026-08-03", price: 100 }, off: 0.234, floor: 0.2, sessions: 45, from: "2016-12-01",
  past: [{ top: "2018-04-10", back: "2019-02-01", sessions: 200 }, { top: "2022-01-06", back: "2023-08-01", sessions: 390 }], ...more });

describe("Bao lâu về lại đỉnh cũ", () => {
  it("tells how far under the old high the price is and since when", () => {
    expect(backText(now())).toBe("Đang thấp hơn 23,4% so với đỉnh cao nhất 100,00 (03/08/2026, giá đã điều chỉnh, tính từ 01/12/2016), đã 45 phiên.");
    expect(backSummary(now())).toBe("thấp hơn đỉnh cao nhất 23%");
  });
  it("gives the record of that depth and that age only", () => {
    expect(backRecord(now())).toMatch(/thấp hơn đỉnh từ 20% đến dưới 30%, chưa tới 60 phiên \(339 lần\): 22% về lại đỉnh trong 60 phiên tiếp theo, 43% trong 250 phiên; riêng từ 7\/2021 là 39%/);
    expect(backRecord(now({ sessions: 60 }))).toMatch(/đã từ 60 phiên \(330 lần\): 10% .*35%.*23%/);
    expect(backRecord(now({ floor: 0.4, off: 0.55 }))).toMatch(/từ 40% trở lên, chưa tới 60 phiên \(42 lần\): 5% .*12%.*8%/);
    expect(backRecord(now({ floor: 0.1, off: 0.1 }))).toMatch(/từ 10% đến dưới 20%.*871 lần/);
  });
  it("lists the ticker's own falls as deep, says none, and says why they all came back", () => {
    expect(pastText(now())).toBe("Trước đó mã này có 2 lần giảm từ 20% trở lên và đều đã về lại đỉnh, tính từ đỉnh: 200 phiên (đỉnh 10/04/2018), 390 phiên (đỉnh 06/01/2022). Lần nào chưa về thì chính là lần đang chạy, nên danh sách này không nói lần này cũng sẽ về.");
    expect(pastText(now({ past: [] }))).toBe("Trong giá đọc được, mã này chưa có lần nào giảm từ 20% trở lên rồi về lại đỉnh.");
    const many = Array.from({ length: 6 }, (_, i) => ({ top: `201${i}-01-01`, back: `201${i}-09-01`, sessions: 10 + i }));
    expect(pastText(now({ past: many }))).toContain("có 6 lần giảm từ 20% trở lên và đều đã về lại đỉnh, mất từ 10 đến 15 phiên tính từ đỉnh; ba lần gần nhất: 13 phiên");
  });
});
