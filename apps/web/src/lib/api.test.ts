import { beforeEach, expect, it, vi } from "vitest";

beforeEach(() => {
  vi.resetModules();
  vi.unstubAllGlobals();
});

it("refreshes an expired csrf token once and retries the mutation", async () => {
  const fetcher = vi.fn()
    .mockResolvedValueOnce(new Response(JSON.stringify({ csrfToken: "old" }), { status: 200 }))
    .mockResolvedValueOnce(new Response(JSON.stringify({ code: "invalid_csrf", message: "expired" }), { status: 403 }))
    .mockResolvedValueOnce(new Response(JSON.stringify({ csrfToken: "new" }), { status: 200 }))
    .mockResolvedValueOnce(new Response(JSON.stringify({ ok: true }), { status: 200 }));
  vi.stubGlobal("fetch", fetcher);

  const { api } = await import("./api");
  await expect(api("profile", { method: "PUT", body: { value: 1 } })).resolves.toEqual({ ok: true });

  expect(fetcher).toHaveBeenCalledTimes(4);
  expect(fetcher.mock.calls[1][1].headers["x-csrf-token"]).toBe("old");
  expect(fetcher.mock.calls[3][1].headers["x-csrf-token"]).toBe("new");
});

it("does not retry unrelated forbidden responses", async () => {
  const fetcher = vi.fn()
    .mockResolvedValueOnce(new Response(JSON.stringify({ csrfToken: "token" }), { status: 200 }))
    .mockResolvedValueOnce(new Response(JSON.stringify({ code: "forbidden", message: "no" }), { status: 403 }));
  vi.stubGlobal("fetch", fetcher);

  const { ApiError, api } = await import("./api");
  await expect(api("profile", { method: "PUT", body: {} })).rejects.toBeInstanceOf(ApiError);
  expect(fetcher).toHaveBeenCalledTimes(2);
});

const answer = (status: number, body: object) => new Response(JSON.stringify(body), { status });
const token = () => answer(200, { csrfToken: "token" });
const sent = (fetcher: ReturnType<typeof vi.fn>, i: number) => JSON.parse(fetcher.mock.calls[i][1].body);
const down = () => answer(502, { code: "bridge_unavailable", message: "Dịch vụ nội bộ chưa sẵn sàng." });

it("sends the first request again when the same save is pressed after an unknown outcome", async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(token()).mockResolvedValueOnce(down()).mockRejectedValueOnce(new TypeError("offline"))
    .mockResolvedValueOnce(answer(200, { ok: 1 })).mockResolvedValueOnce(answer(200, { ok: 2 }));
  vi.stubGlobal("fetch", fetcher);
  const { api } = await import("./api");
  const press = (id: string) => api("journal", { method: "POST", body: { reason: "a", request_id: id } });
  await expect(press("r1")).rejects.toMatchObject({ failure: { code: "bridge_unavailable", message: expect.stringMatching(/Chưa rõ đã lưu hay chưa.*không ghi trùng/) } });
  await expect(press("r2")).rejects.toMatchObject({ failure: { code: "network" } });
  await expect(press("r3")).resolves.toEqual({ ok: 1 });
  await press("r4");  // saved: the same words later are a new entry
  expect([1, 2, 3, 4].map((i) => sent(fetcher, i).request_id)).toEqual(["r1", "r1", "r1", "r4"]);
});

it("treats changed content as another save", async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(token()).mockResolvedValueOnce(down()).mockResolvedValueOnce(answer(200, {}));
  vi.stubGlobal("fetch", fetcher);
  const { api } = await import("./api");
  await expect(api("journal", { method: "POST", body: { reason: "a", request_id: "r1" } })).rejects.toThrow();
  await api("journal", { method: "POST", body: { reason: "b", request_id: "r2" } });
  expect(sent(fetcher, 2).request_id).toBe("r2");
});

it("uses the reloaded version once the server says the first request never landed", async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(token()).mockResolvedValueOnce(down())
    .mockResolvedValueOnce(answer(409, { code: "version_conflict", message: "cũ" })).mockResolvedValueOnce(answer(200, { version: 6 }));
  vi.stubGlobal("fetch", fetcher);
  const { api } = await import("./api");
  const press = (version: number, id: string) => api("screener", { method: "PUT", body: { name: "Rẻ", expected_version: version, request_id: id } });
  await expect(press(4, "r1")).rejects.toThrow();
  await expect(press(5, "r2")).resolves.toEqual({ version: 6 });
  expect([2, 3].map((i) => sent(fetcher, i))).toEqual([{ name: "Rẻ", expected_version: 4, request_id: "r1" }, { name: "Rẻ", expected_version: 5, request_id: "r2" }]);
});

it("does not send new content when the first request was already recorded", async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(token()).mockResolvedValueOnce(down()).mockResolvedValue(answer(409, { code: "request_reused", message: "đã ghi" }));
  vi.stubGlobal("fetch", fetcher);
  const { api } = await import("./api");
  const press = (version: number, id: string) => api("screener", { method: "PUT", body: { name: "Rẻ", expected_version: version, request_id: id } });
  await expect(press(4, "r1")).rejects.toThrow();
  await expect(press(5, "r2")).rejects.toMatchObject({ failure: { code: "request_reused" } });
  expect(fetcher).toHaveBeenCalledTimes(3);
});

it("keeps the plain message for reads, previews and PDF reading, which save nothing", async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(token()).mockImplementation(async () => down());
  vi.stubGlobal("fetch", fetcher);
  const { api } = await import("./api");
  for (const [path, body] of [["ledger/import-tcbs", { request_id: "a" }], ["journal/import", { commit: false, request_id: "a" }],
    ["bank-figures/MBB/read-pdf", { request_id: "a" }], ["equity-budget/new-money", { amount: "1" }]] as const)
    await expect(api(path, { method: "POST", body })).rejects.toMatchObject({ failure: { message: "Dịch vụ nội bộ chưa sẵn sàng." } });
  await expect(api("ledger")).rejects.toMatchObject({ failure: { message: "Dịch vụ nội bộ chưa sẵn sàng." } });
});
