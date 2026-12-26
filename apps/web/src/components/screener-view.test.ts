import { describe, expect, it } from "vitest";
import { matches, savedScreenId, steadyText } from "./screener-view";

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
  it("shows the figure behind each of the two criteria, and nothing for the others", () => {
    const s = { beat: 21, windows: 25, fall: "0.3120", from: "2023-11", to: "2026-11" };
    expect(steadyText("beat3y", s)).toBe(" (21/25)");
    expect(steadyText("fall3y", s)).toBe(" (giảm 31,2%)");
    expect(steadyText("verdict", s) + steadyText("beat3y", null)).toBe("");
  });
});
