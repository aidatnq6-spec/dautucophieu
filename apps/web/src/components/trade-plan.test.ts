import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { HELD_RECORD } from "./stop-levels";
import { PlanOfEntry, planFor, planStats, resultText, statText, type PlanPick, type PlanView } from "./trade-plan";

const pick: PlanPick = { symbol: "FPT", stop: "85.50", stop_from: "old_low", targets: [{ name: "old_high", level: "111.00" }, { name: "wave", level: "129.00" }] };
const targets: PlanView["targets"] = [{ name: "old_high", level: "111", gain: "0.11", ratio: "0.76" }];

describe("Kế hoạch lúc mua", () => {
  it("takes the price of the form, leaves out a target it has passed, and refuses a stop above it", () => {
    expect(planFor(pick, "100000")).toEqual({ price: "100000", stop: "85.50", stop_from: "old_low", targets: pick.targets });
    expect(planFor(pick, "111000")!.targets.map((t) => t.name)).toEqual(["wave"]);
    expect(planFor(pick, "85500")).toBeNull();
  });
  it("keeps and follows the owner's own target like the other two", () => {
    const own = { ...pick, targets: [...pick.targets, { name: "own" as const, level: "115" }] };
    expect(planFor(own, "112000")!.targets.map((t) => t.name)).toEqual(["wave", "own"]);
    const view: PlanView = { loss: "0.05", targets: [{ name: "own", level: "115", gain: "0.15", ratio: "3.00" }], result: { status: "ok", since: "2026-12-25", to: "2027-03-01", stop_on: null, targets: { own: "2027-01-06" }, stop_now: null } };
    expect(resultText(view.result, view.targets)[1]).toBe("Tới mốc tự nhập lần đầu ngày 06/01/2027.");
    expect(planStats([view])).toEqual([{ name: "own", won: 1, lost: 0, open: 0, needed: 0.25 }]);
  });
  it("dates what was reached and says what was not", () => {
    expect(resultText({ status: "ok", since: "2026-12-25", to: "2027-01-06", stop_on: "2027-01-05", targets: { old_high: null }, stop_now: null }, targets))
      .toEqual(["Đóng cửa dưới mức dừng lỗ lần đầu ngày 05/01/2027.", "Chưa tới mốc đỉnh cũ."]);
    expect(resultText({ status: "ok", since: "2026-12-25", to: "2027-01-06", stop_on: null, targets: { old_high: "2027-01-06" }, stop_now: null }, targets))
      .toEqual(["Chưa phiên nào đóng cửa dưới mức dừng lỗ.", "Tới mốc đỉnh cũ lần đầu ngày 06/01/2027."]);
  });
  it("counts a plan once its closes have reached the target or gone under the stop, whichever came first", () => {
    const view = (at: string | null, stop: string | null): PlanView => ({ loss: "0.05", targets: [{ name: "old_high", level: "111", gain: "0.15", ratio: "3.00" }],
      result: { status: "ok", since: "2026-12-25", to: "2027-03-01", stop_on: stop, targets: { old_high: at }, stop_now: null } });
    const views = [view("2027-01-05", null), view("2027-01-05", "2027-02-01"), view("2027-02-05", "2027-02-01"), view(null, "2027-02-01"), view(null, null)];
    expect(planStats(views)).toEqual([{ name: "old_high", won: 2, lost: 2, open: 1, needed: 0.25 }]);
    expect(statText(planStats(views)[0])).toBe("Đỉnh cũ: mới có 4 kế hoạch đã tới mốc lời hoặc mức dừng lỗ, cần ít nhất 5 để tính tỷ lệ. 1 kế hoạch chưa ngã ngũ.");
    expect(statText(planStats([...views, view("2027-01-05", null)])[0])).toBe("Đỉnh cũ: 3 trong 5 kế hoạch tới mốc lời trước mức dừng lỗ (60%); với các tỷ lệ lời/lỗ đã đặt, cần khoảng 25% để hòa vốn. 1 kế hoạch chưa ngã ngũ.");
    expect(planStats([{ loss: "0.05", targets: [], result: { status: "waiting", since: "2026-12-25" } }])).toEqual([]);
  });
  it("sets the record of holding on beside a stop that was passed, and only there", () => {
    const shown = (stop_on: string | null) => renderToStaticMarkup(createElement(PlanOfEntry, { plan: { price: "100000", stop: "85.50", stop_from: "old_low", targets: [] } as never,
      view: { loss: "0.145", targets: [], result: { status: "ok", since: "2026-12-25", to: "2027-01-06", stop_on, targets: {}, stop_now: null } } }));
    expect(shown("2027-01-05")).toContain(HELD_RECORD);
    expect(shown(null)).not.toContain(HELD_RECORD);
  });
  it("says why nothing can be followed", () => {
    expect(resultText({ status: "missing", reason: "no_price_then" }, targets)[0]).toContain("chưa có giá đã lưu");
    expect(resultText({ status: "waiting", since: "2026-12-25" }, targets)).toEqual(["Chưa có phiên nào sau 25/12/2026 để so."]);
  });
});
