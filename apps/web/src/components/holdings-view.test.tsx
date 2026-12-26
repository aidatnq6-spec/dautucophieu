import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { HoldingsView } from "./holdings-view";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
const buy = (id: string, day: string, security = "FPT") => ({ event_id: id, type: "buy", effective_at: day, sequence: 0, security_id: security, quantity: 100, price: "20000", fee: "0", tax: "0" });
const holding = (security_id: string) => ({ security_id, quantity: 100, pending_quantity: 0, total_cost: "2000000", average_cost: "20000", blocked_by: [] });
const show = (events = [buy("a", "2026-01-05"), buy("b", "2026-01-06"), buy("c", "2026-01-07", "HPG")]) => {
  const props = { onOpen: vi.fn(), onSaved: vi.fn(), onCancelLine: vi.fn() };
  render(<HoldingsView positions={[holding("FPT"), holding("HPG")]} events={events} version={3} stale={false} open {...props} />);
  return props;
};

it("adds a holding with a purchase form", () => {
  const { onOpen } = show();
  fireEvent.click(screen.getByRole("button", { name: "Thêm cổ phiếu" }));
  expect(onOpen).toHaveBeenCalled();
  expect((screen.getByLabelText("Loại giao dịch") as HTMLSelectElement).value).toBe("buy");
});

it("buys more of a holding or sells it with the ticker filled in and only the figures of the order left to type", () => {
  show();
  const value = (label: string) => (screen.getByLabelText(label) as HTMLInputElement).value;
  fireEvent.click(screen.getByRole("button", { name: "Mua thêm HPG" }));
  expect([value("Loại giao dịch"), value("Mã cổ phiếu"), value("Số lượng"), value("Giá thực hiện (đ/cp)")]).toEqual(["buy", "HPG", "", ""]);
  expect(screen.queryByText(/bán được/)).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Bán FPT" }));  // from one row to another: a fresh form
  expect([value("Loại giao dịch"), value("Mã cổ phiếu"), value("Số lượng")]).toEqual(["sell", "FPT", ""]);
  expect(screen.getByText("Sổ đang có 100 cổ phiếu FPT bán được.")).toBeTruthy();
});

it("opens the only line of a holding directly, and lists the lines when there are several", () => {
  show();
  fireEvent.click(screen.getByRole("button", { name: "Sửa cổ phiếu HPG" }));
  expect((screen.getByLabelText("Ngày giao dịch") as HTMLInputElement).value).toBe("2026-01-07");
  fireEvent.click(screen.getByRole("button", { name: "Sửa cổ phiếu FPT" }));
  const lines = screen.getByRole("table", { name: "Các dòng sổ của FPT" });
  expect(within(lines).getAllByRole("row")).toHaveLength(3);
  fireEvent.click(within(lines).getAllByRole("button", { name: /^Sửa dòng/ })[1]);
  expect((screen.getByLabelText("Ngày giao dịch") as HTMLInputElement).value).toBe("2026-01-06");
});

it("removes a holding only on yes, in one request", async () => {
  const fetcher = vi.fn().mockImplementation(async (url: string) => new Response(JSON.stringify(url.endsWith("session") ? { csrfToken: "t" } : { version: 4 })));
  vi.stubGlobal("fetch", fetcher);
  const confirm = vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
  const { onSaved } = show();
  const button = screen.getByRole("button", { name: "Xóa cổ phiếu FPT" });
  fireEvent.click(button);
  expect(confirm.mock.calls[0][0]).toMatch(/2 dòng[\s\S]*ghi lệnh Bán/);
  expect(fetcher).not.toHaveBeenCalled();
  fireEvent.click(button);
  await waitFor(() => expect(onSaved).toHaveBeenCalled());
  expect(JSON.parse(fetcher.mock.calls[1][1].body)).toMatchObject({ security_id: "FPT", expected_version: 3 });
});
