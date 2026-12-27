import { describe, expect, it } from "vitest";
import type { Channels } from "./bar-channels";
import { KEY_RECORD, keyText } from "./key-level";

const at = (state: "below" | "inside", close: string, under: boolean) => ({ symbol: "HPG", frame: "W", basis: "ohlc",
  status: { state, since: "2026-12-07", close, lower: "26", upper: "35", key: { date: "2026-11-02", price: "24.5", under } } }) as unknown as Channels;

describe("Key Level", () => {
  it("tells the two cases after a channel is left", () => {
    expect(keyText(at("below", "24", true))).toBe("Key Level (đáy đã xác nhận gần nhất): 24,50, nến 02/11/2026. Giá đóng cửa 24,00 đã dưới mức này: bài gọi là đảo chiều.");
    expect(keyText(at("below", "25", false))).toContain("đã ra khỏi kênh nhưng đóng cửa 25,00 còn trên mức này");
    expect(keyText(at("inside", "30", false))).toMatch(/30,00 còn trên mức này\.$/);
    expect(keyText({ status: null } as Channels)).toBeNull();
  });
  it("sets the record beside the lesson's claim", () => expect(KEY_RECORD).toMatch(/35% lên đỉnh mới trước, 57%/));
});
