import { describe, expect, it } from "vitest";
import { planFor, resultText, type PlanPick, type PlanView } from "./trade-plan";

const pick: PlanPick = { symbol: "FPT", stop: "85.50", stop_from: "old_low", targets: [{ name: "old_high", level: "111.00" }, { name: "wave", level: "129.00" }] };
const targets: PlanView["targets"] = [{ name: "old_high", level: "111", gain: "0.11", ratio: "0.76" }];

describe("Kế hoạch lúc mua", () => {
  it("takes the price of the form, leaves out a target it has passed, and refuses a stop above it", () => {
    expect(planFor(pick, "100000")).toEqual({ price: "100000", stop: "85.50", stop_from: "old_low", targets: pick.targets });
    expect(planFor(pick, "111000")!.targets.map((t) => t.name)).toEqual(["wave"]);
    expect(planFor(pick, "85500")).toBeNull();
  });
  it("dates what was reached and says what was not", () => {
    expect(resultText({ status: "ok", since: "2026-12-25", to: "2027-01-06", stop_on: "2027-01-05", targets: { old_high: null }, stop_now: null }, targets))
      .toEqual(["Đóng cửa dưới mức dừng lỗ lần đầu ngày 05/01/2027.", "Chưa tới mốc đỉnh cũ."]);
    expect(resultText({ status: "ok", since: "2026-12-25", to: "2027-01-06", stop_on: null, targets: { old_high: "2027-01-06" }, stop_now: null }, targets))
      .toEqual(["Chưa phiên nào đóng cửa dưới mức dừng lỗ.", "Tới mốc đỉnh cũ lần đầu ngày 06/01/2027."]);
  });
  it("says why nothing can be followed", () => {
    expect(resultText({ status: "missing", reason: "no_price_then" }, targets)[0]).toContain("chưa có giá đã lưu");
    expect(resultText({ status: "waiting", since: "2026-12-25" }, targets)).toEqual(["Chưa có phiên nào sau 25/12/2026 để so."]);
  });
});
