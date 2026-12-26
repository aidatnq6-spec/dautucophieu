import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { TransactionForm } from "./transaction-form";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
const today = new Date(Date.now() + 7 * 3_600_000).toISOString().slice(0, 10);
const answer = (status: number, body: object) => new Response(JSON.stringify(body), { status });
const save = () => fireEvent.submit(screen.getByRole("form", { name: "Ghi nhận giao dịch" }));

it("sends the same line again, not a second one, when save is pressed after a lost answer", async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(answer(200, { csrfToken: "t" }))
    .mockResolvedValueOnce(answer(502, { code: "bridge_unavailable", message: "Lỗi." })).mockResolvedValueOnce(answer(200, { version: 1 }));
  vi.stubGlobal("fetch", fetcher);
  const onSaved = vi.fn();
  render(<TransactionForm ledgerVersion={0} events={[]} editing={null} onSaved={onSaved} />);
  fireEvent.change(screen.getByLabelText("Số tiền (đ)"), { target: { value: "5000000" } });
  save();
  await screen.findByText(/Chưa rõ đã lưu hay chưa/);
  save();
  await waitFor(() => expect(onSaved).toHaveBeenCalled());
  expect(fetcher.mock.calls[2][1].body).toBe(fetcher.mock.calls[1][1].body);
});

it("asks before adding a line the ledger already has that day, and saves it only on yes", async () => {
  const fetcher = vi.fn().mockImplementation(async (url: string) => answer(200, url.endsWith("session") ? { csrfToken: "t" } : { version: 2 }));
  vi.stubGlobal("fetch", fetcher);
  const confirm = vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
  const onSaved = vi.fn();
  render(<TransactionForm ledgerVersion={1} editing={null} onSaved={onSaved}
    events={[{ event_id: "d", type: "deposit", effective_at: today, sequence: 0, amount: "5000000" }]} />);
  fireEvent.change(screen.getByLabelText("Số tiền (đ)"), { target: { value: "5000000" } });
  save();
  expect(confirm.mock.calls[0][0]).toMatch(/đã có một dòng giống hệt/i);
  expect(fetcher.mock.calls.filter(([url]) => String(url).includes("ledger/events"))).toHaveLength(0);
  save();
  await waitFor(() => expect(onSaved).toHaveBeenCalled());
});
