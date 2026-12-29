import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { cellText, changeText, LoanNotes, type LoanCell, type LoanNotesView } from "./loan-notes";

const figure = (so: string, more = {}): LoanCell => ({ so, sau_du_phong: false, gach: false, trang: 30, dong: [{ nhan: "Cho vay", so }], ...more });

describe("cellText", () => {
  it("gives the figure with one decimal, and says a printed dash and an amount after the provision", () => {
    expect(cellText(figure("3246934711026"), "ngan")).toBe("3.246,9 tỷ");
    expect(cellText(figure("0", { gach: true }), "ngan")).toBe("công ty ghi “-”");
    expect(cellText(figure("16399262097494", { sau_du_phong: true }), "ngan")).toBe("16.399,3 tỷ (sau dự phòng)");
  });
  it("says why a figure is missing, never that there are no loans", () => {
    const why = (ly_do: string) => cellText({ ly_do } as LoanCell, "dai");
    expect(why("khong_thay")).toBe("thiếu: không thấy dòng cho vay trong thuyết minh (không có nghĩa là không cho vay)");
    expect(why("khong_khop")).toContain("không cộng khớp bảng cân đối");
    expect(why("ben_lien_quan")).toContain("chỉ thấy phần cho bên liên quan vay");
    expect(why("khong_dong")).toContain("dòng 265");
    expect(why("dong_gach")).toContain("dòng 265");
    expect(why("mau_cu")).toContain("cột Cho vay");
  });
});

describe("changeText", () => {
  it("compares one note's own two columns, with a share only from a figure above nothing", () => {
    expect(changeText({ dau: figure("1158911938627"), cuoi: figure("3246934711026"), thay_doi: "2088022772399" })).toBe("+2.088,0 tỷ (+180%)");
    expect(changeText({ dau: figure("0", { gach: true }), cuoi: figure("8051619178"), thay_doi: "8051619178" })).toBe("+8,1 tỷ");
    expect(changeText({ dau: figure("5"), cuoi: { ly_do: "khong_khop" }, thay_doi: null })).toBe("—");
  });
});

describe("LoanNotes", () => {
  const none: LoanCell = { ly_do: "khong_dong" };
  const view: LoanNotesView = { thieu: false, ky: [{ ky: "Quý 2/2026", ngay: "2026-07-30", tieu_de: "BCTC quý 2", nguon: "https://x/a", soat_xet: false, thay_ban_soat_xet: true,
    ngan: { dau: figure("10000000000"), cuoi: figure("20000000000", { dong: [{ nhan: "Cho vay", so: "15000000000" }, { nhan: "Cho vay khác", so: "5000000000" }] }), thay_doi: "10000000000" },
    dai: { dau: none, cuoi: none, thay_doi: null } }] };
  it("names the statement, its page, each loan line, and that the reviewed one did not read", () => {
    const html = renderToStaticMarkup(<LoanNotes symbol="AAA" view={view} />);
    for (const text of ["Quý 2/2026", "30/07/2026", "trang 30", "https://x/a", "Cho vay khác 5,0 tỷ", "bản soát xét không đọc được", "+10,0 tỷ (+100%)"]) expect(html).toContain(text);
  });
  it("says that no statement from 2026 is kept", () => {
    expect(renderToStaticMarkup(<LoanNotes symbol="AAA" view={{ thieu: true, ky: [] }} />)).toContain("Chưa có báo cáo tài chính từ 2026");
  });
});
