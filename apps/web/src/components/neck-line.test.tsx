import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { NeckLine, type Neck, neckNotes, neckShort, neckSummary, neckText } from "./neck-line";
import type { PullbackView } from "./pullback-line";

const neck: Neck = { kind: "high", state: "waiting", left: "2026-09-01", head: "2026-10-05", right: "2026-11-16", neck: 52.4, edge: 60.1, on: null, sessions: 8 };
const view = (n: Neck | null, index = false): PullbackView => ({ symbol: "FPT", index, reason: null, bar: "2026-12-25", now: null, phase: null, neck: n, gaps: null });
const html = (d: PullbackView | null) => renderToStaticMarkup(<NeckLine pullback={{ data: d }} onAlert={() => undefined} />);
const noted = (d: PullbackView) => renderToStaticMarkup(<>{neckNotes(d)}</>);

describe("Đường cổ", () => {
  it("tells the line and the shoulder while neither has been passed", () => {
    expect(neckText(neck)).toBe("Vai đầu vai: vai trái 01/09/2026, đầu 05/10/2026, vai phải 16/11/2026. Chờ đóng cửa dưới đường cổ 52,40 để xác nhận; đóng cửa trên vai phải 60,10 thì mẫu hỏng.");
    expect(neckText({ ...neck, kind: "low", neck: 60.1, edge: 52.4 })).toContain("Vai đầu vai ngược: vai trái 01/09/2026, đầu 05/10/2026, vai phải 16/11/2026. Chờ đóng cửa trên đường cổ 60,10 để xác nhận; đóng cửa dưới vai phải 52,40 thì mẫu hỏng.");
    expect(neckSummary(neck)).toBe("vai đầu vai đang chờ, đường cổ 52,40");
    expect(html(view(neck))).toContain("Đặt cảnh báo FPT dưới 52,40");
    expect(html(view({ ...neck, kind: "low" }))).toContain("Đặt cảnh báo FPT trên 52,40");
  });
  it("dates the close that settled it, and offers no alert then", () => {
    const lost = { ...neck, state: "passed" as const, on: "2026-12-22" };
    expect(neckText(lost)).toContain("Đã đóng cửa dưới đường cổ ngày 22/12/2026.");
    expect(neckText({ ...lost, state: "failed" })).toContain("Đã đóng cửa trên vai phải ngày 22/12/2026, mẫu hỏng.");
    expect(html(view(lost))).not.toContain("Đặt cảnh báo");
  });
  it("says how far the shape really went, beside any session, each kind with its own figures (Elliott, Bài 23)", () => {
    const top = noted(view(neck)), low = noted(view({ ...neck, kind: "low" }));
    expect(top).toMatch(/1H 35%, 2H 8%, 3H 1%, 4H 0%.*phiên bất kỳ.*25%, 5%, 0%, 0%.*không khác nhau rõ/);
    expect(low).toMatch(/1H 43%, 2H 28%, 3H 20%, 4H 15%.*phiên bất kỳ.*40%, 25%, 18%, 13%.*không khác nhau rõ/);
    expect(top).not.toContain("1H 43%");
    expect(neckShort(view(neck))).not.toContain("H ");
  });
  it("tells that the record has faded, none for an index, and nothing without a shape", () => {
    expect(neckShort(view(neck))).toBe("thủng đường cổ thì kém hơn thường sau 20 phiên, nhưng không còn rõ từ 7/2021");
    expect(neckShort(view({ ...neck, kind: "low" }))).toBe("vượt đường cổ thì không khác thường rõ");
    expect(neckShort(view({ ...neck, state: "failed" }))).toBeNull();
    expect(neckShort(view(neck, true))).toContain("chưa đo cho chỉ số");
    expect(noted(view(neck))).toContain("153 lần");
    expect(noted(view(neck, true))).not.toContain("153 lần");
    expect(noted(view(neck, true))).not.toContain("1H");
    expect(noted(view(neck))).toContain("Không phải tín hiệu mua bán");
    for (const d of [null, view(null)]) expect(html(d)).toBe("");
  });
});
