import { describe, expect, it } from "vitest";
import { flagParts, moreTitle, toldRules } from "./buy-signs";
import type { Steps } from "./six-steps-text";

const steps = (signs: Partial<Steps["signs"]>, count: number, flat = false) => ({ signs: { week_down: false, under_ma50: false, near_low: false, narrow: false, ...signs }, count, flat: { flat } }) as Steps;

describe("Bố cục Kiểm tra trước khi mua", () => {
  it("warns only of the holding, the pyramid and a fast rise; a burst and a far week are only told", () => {
    const kinds = (list: { kind: string }[]) => list.map((f) => f.kind);
    const parts = flagParts([{ kind: "ticker" }, { kind: "fomo" }, { kind: "far_week" }, { kind: "burst" }, { kind: "narrow_room" }, { kind: "near_low" }, { kind: "average_down" }]);
    expect([kinds(parts.warnings), kinds(parts.signs), kinds(parts.told)]).toEqual([["ticker", "fomo", "average_down"], ["narrow_room", "near_low"], ["far_week", "burst"]]);
  });
  it("does not list again the rules that say what the signs above say", () => {
    expect([...toldRules(steps({ week_down: true, narrow: true }, 2), false)]).toEqual(["week_down", "room_narrow"]);
    expect([...toldRules(steps({ week_down: true, under_ma50: true, near_low: true }, 3, true), true)].sort())
      .toEqual(["flat60", "hinge_in", "hinge_up", "low_near", "ma50_below", "signs_three", "week_down"]);
    expect(toldRules(null, false).size).toBe(0);
  });
  it("names what is waiting under Xem thêm", () => {
    expect(moreTitle([])).toBe("Xem thêm: dư địa giá, sáu bước");
    expect(moreTitle([{ kind: "burst" }, { kind: "far_week" }])).toBe("Xem thêm: dư địa giá, sáu bước, phiên bùng nổ, xa MA10 tuần");
  });
});
