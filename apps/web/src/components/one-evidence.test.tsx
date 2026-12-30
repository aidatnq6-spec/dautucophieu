import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { BuySigns } from "./buy-signs";
import { type DonchianView, donchianNotes } from "./donchian-channel";
import { ONE_EVIDENCE, OneEvidence } from "./one-evidence";

const line = (p: number) => [{ t: "2026-12-14", p }, { t: "2026-12-21", p }];
const view: DonchianView = { symbol: "FPT", index: false, frame: "1D", reason: null, bar: "2026-12-21", close: 58, level: null, break: null, middle: null,
  channel: { upper: 60, middle: 55, lower: 50, width: 0.2, narrower: 0.12, size: "narrow", out: null, out_size: null, lines: { upper: line(60), middle: line(55), lower: line(50) } } };

describe("Nhiều xác nhận, một bằng chứng (Elliott, Bài 14, 30/12/2026)", () => {
  it("says how often each reading agrees at a break, on any day, and what the four steps did", () => {
    for (const told of ["2.641 lần", "luôn trên mức giữa", "99,9%", "98%", "94%", "khoảng một nửa", "163 lần", "không rõ"]) expect(ONE_EVIDENCE).toContain(told);
  });
  it("is folded in the signs before a buy", () => {
    const html = renderToStaticMarkup(<BuySigns symbol="FPT" steps={null} hinge={null} />);
    expect(html).toContain(renderToStaticMarkup(<OneEvidence />));
    expect(html).toContain("<details><summary>Nhiều xác nhận, một bằng chứng</summary>");
  });
  it("stands in the notes of the daily channel of a ticker only", () => {
    const noted = (v: DonchianView) => renderToStaticMarkup(<>{donchianNotes(v)}</>);
    expect(noted(view)).toContain(ONE_EVIDENCE);
    expect(noted({ ...view, index: true })).not.toContain(ONE_EVIDENCE);
    expect(noted({ ...view, frame: "1W" })).not.toContain(ONE_EVIDENCE);
  });
});
