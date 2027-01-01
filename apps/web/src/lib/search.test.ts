import { describe, expect, it } from "vitest";
import { search, wanted, type SearchEntry } from "./search";
import stored from "./search-index.json";

const index = stored as SearchEntry[];
const find = (q: string, lately: string | null = null) => search(q, index, ["FPT", "HPG", "VCB"], lately);

describe("search", () => {
  it("finds the owner's example, TARA, in its tab", () => {
    expect(find("TARA")[0]).toMatchObject({ title: "Sổ rủi ro", where: "Vĩ mô › Tổng quan", href: "/macro#tong-quan", heading: { title: "Sổ rủi ro", level: 2 } });
    expect(find("tara nằm ở tab nào?")[0].title).toBe("Sổ rủi ro");
  });

  it("needs no accents, and other words lead there too", () => {
    expect(find("so rui ro")[0].title).toBe("Sổ rủi ro");
    expect(find("thác nước")[0]).toMatchObject({ title: "Vì sao tài sản tháng này thay đổi?", href: "/portfolio#hieu-qua" });
    expect(find("5 áp lực", "FPT")[0].href).toMatch(/^\/research\/FPT#/);
    expect(find("bản đồ nhiệt phiên")[0]).toMatchObject({ where: "Bản tin mới nhất", href: "/reports/*" });
    expect(find("dot plot")[0].href).toBe("/macro#the-gioi");
    expect(find("tháp tài sản")[0].href).toBe("/profile?tab=tai-san");
    expect(find("định giá")[0]).toMatchObject({ title: "Định giá", href: "/fair-value", heading: null });
  });

  it("puts a page typed by its whole name first, even when part of the name is a word said around it", () => {
    expect(find("trang mã", "FPT")[0]).toMatchObject({ title: "Trang mã", href: "/research/FPT" });
  });

  it("opens a ticker, and a block of the ticker page on the ticker typed or seen last", () => {
    expect(find("hpg")[0]).toMatchObject({ title: "HPG", href: "/research/HPG" });
    expect(find("HP")[0].href).toBe("/research/HPG");
    expect(find("HPG tồn kho")[0].href).toMatch(/^\/research\/HPG#/);
    expect(find("báo cáo bộ phận", "FPT")[0]).toMatchObject({ where: "Trang mã FPT › Tài chính", href: "/research/FPT#tai-chinh" });
    expect(find("báo cáo bộ phận").every((h) => !h.href.startsWith("/research"))).toBe(true);  // no ticker to open it on
  });

  it("shows where a word stands in a caption when it is not in the name", () => {
    const made: SearchEntry[] = [{ title: "Khối A", level: 2, page: "/x", label: "Trang X", text: "Một chú thích dài nói về đường cong lợi suất của trái phiếu." }];
    expect(search("duong cong", made, [], null)[0]).toMatchObject({ title: "Khối A", snippet: expect.stringContaining("đường cong lợi suất") });
    expect(search("khối a", made, [], null)[0].snippet).toBeNull();
  });

  it("gives at most eight, and nothing for words found nowhere or left empty", () => {
    expect(find("tài sản").length).toBeLessThanOrEqual(8);
    expect(find("zzzz")).toEqual([]);
    expect(find("  ")).toEqual([]);
    expect(wanted("mở trang định giá")).toBe("dinh gia");
    expect(wanted("mở")).toBe("mo");  // only filler: taken as typed
  });
});
