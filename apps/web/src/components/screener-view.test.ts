import { describe, expect, it } from "vitest";
import { matches, savedScreenId, sizeText, steadiestFirst, steadyText } from "./screener-view";

const row = { symbol: "FPT", values: { verdict: "cheap", quality: null, chain: ["tailwind", "neutral"] }, missing: { quality: "Chưa có F-Score" } };

it("keeps a ticker when every chosen criterion has one of its chosen values, and never on missing data", () => {
  expect(matches({ verdict: ["cheap", "fair"] }, row)).toEqual({ ok: true, lacking: [] });
  expect(matches({ verdict: ["expensive"] }, row)).toEqual({ ok: false, lacking: [] });
  expect(matches({ chain: ["neutral"] }, row)).toEqual({ ok: true, lacking: [] });
  expect(matches({ verdict: ["cheap"], quality: ["strong"] }, row)).toEqual({ ok: false, lacking: ["quality"] });
  expect(matches({}, row)).toEqual({ ok: true, lacking: [] });
});

it("finds the screen just saved by its new id, not by a name another screen may share", () => {
  const before = [{ id: "a", name: "Rẻ" }];
  const after = [{ id: "a", name: "Rẻ" }, { id: "b", name: "Rẻ" }];
  expect(savedScreenId(before, after, null)).toBe("b");
  expect(savedScreenId(after, after, "a")).toBe("a");  // an edit keeps its id
});

describe("Cổ phiếu bền bỉ 3 năm", () => {
  it("puts the steadiest first: more periods, then the shallower fall, tickers without the figures last", () => {
    const r = (symbol: string, beat?: number, fall = "0.3000") => ({ row: { symbol, values: {}, missing: {}, steady: beat === undefined ? null : { beat, windows: 25, fall, from: "2023-11", to: "2026-11" } } });
    const list = [r("DDD"), r("AAA", 4), r("BBB", 21, "0.4000"), r("CCC", 21, "0.2000"), r("AAB")];
    expect(steadiestFirst(list).map((x) => x.row.symbol)).toEqual(["CCC", "BBB", "AAA", "AAB", "DDD"]);
  });
  it("shows the figure behind each of the two criteria, and nothing for the others", () => {
    const s = { beat: 21, windows: 25, fall: "0.3120", from: "2023-11", to: "2026-11" };
    expect(steadyText("beat3y", s)).toBe(" (21/25)");
    expect(steadyText("fall3y", s)).toBe(" (giảm 31,2%)");
    expect(steadyText("verdict", s) + steadyText("beat3y", null)).toBe("");
  });
});

it("shows the market cap and the average volume beside their groups", () => {
  const r = { cap: "36912400000000", volume15: 46355 };
  expect(sizeText("cap", r)).toBe(" (36.912 tỷ)");
  expect(sizeText("volume15", r)).toBe(" (46.355 cp)");
  expect(sizeText("verdict", r) + sizeText("cap", { cap: null })).toBe("");
});

it("the criteria in use are told in words", async () => {
  const { criteriaText } = await import("./screener-view");
  const known = { verdict: { label: "Định giá", values: { cheap: "Rẻ", fair: "Hợp lý" } }, held: { label: "Đang nắm", values: { yes: "Có" } } };
  expect(criteriaText({ verdict: ["cheap", "fair"], held: ["yes"] }, known)).toBe("Định giá: Rẻ hoặc Hợp lý; Đang nắm: Có");
  expect(criteriaText({}, known)).toBe("chưa chọn tiêu chí nào, hiện mọi mã");
});
