import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "./api";
import { patient } from "./patient";

const failure = (status: number) => new ApiError({ status, code: "x", message: "m", fields: [] });

describe("a board still being worked out", () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it("is asked for again after the web gave up waiting", async () => {
    const ask = vi.fn().mockRejectedValueOnce(failure(502)).mockResolvedValue("bảng");
    const got = patient(ask, () => true);
    await vi.runAllTimersAsync();
    expect(await got).toBe("bảng");
    expect(ask).toHaveBeenCalledTimes(2);
  });
  it("says so after the third time", async () => {
    const ask = vi.fn().mockRejectedValue(failure(502));
    const got = patient(ask, () => true).catch((e: ApiError) => e);
    await vi.runAllTimersAsync();
    expect(((await got) as ApiError).failure.status).toBe(502);
    expect(ask).toHaveBeenCalledTimes(3);
  });
  it("does not ask again for another error, or once the page is left", async () => {
    const other = vi.fn().mockRejectedValue(failure(503)), left = vi.fn().mockRejectedValue(failure(502));
    let live = true;
    const a = patient(other, () => true).catch((e: ApiError) => e), b = patient(left, () => live).catch((e: ApiError) => e);
    live = false;
    await vi.runAllTimersAsync();
    expect(((await a) as ApiError).failure.status).toBe(503);
    expect(((await b) as ApiError).failure.status).toBe(502);
    expect([other, left].map((f) => f.mock.calls.length)).toEqual([1, 1]);
  });
});
