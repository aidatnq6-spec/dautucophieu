import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Mã có phân kỳ (spec 2026-12-28-ma-co-phan-ky-design.md).
test("the tickers waiting for Confirm and just past it are listed, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 1280, height: 900 });
  const point = { t: "2026-08-03", on: "2026-08-05", price: 21, value_t: "2026-08-10", value: -1.2 };
  const row = { symbol: "FPT", close: 74, gap: 0.0135, kind: "low", known: "2026-10-20", passed: null, passed_t: null, points: [point, { ...point, on: "2026-10-07" }], confirm: { t: "2026-08-31", on: "2026-09-03", price: "75.00" } };
  await page.route("**/api/internal/trend/divergences", (route) => route.fulfill({ json: { hours: { bar: "2026-12-25T14:00:00", checked: 57, missing: ["TCX", "VPL"] }, date: "2026-12-25", checked: 58, missing: ["TCX"], held: ["FPT"], kinds: {
    "macd-week": { older: ["VCB"], waiting: [row], passed: [{ ...row, symbol: "HPG", kind: "high", passed: "2026-12-22", passed_t: "2026-12-21", sessions: 3 }] },
    "macd-day": { older: [], waiting: [{ ...row, symbol: "MBB" }], passed: [] }, "rsi-week": { older: [], waiting: [], passed: [] }, "rsi-day": { older: [], waiting: [], passed: [] },
    "macd-hour": { older: [], waiting: [], passed: [{ ...row, symbol: "SSI", passed: "2026-12-25T10:00:00", passed_t: 1, sessions: 3, points: [{ ...point, on: "2026-12-15T09:00:00" }, { ...point, on: "2026-12-23T14:00:00" }] }] },
    "rsi-hour": { older: [], waiting: [], passed: [] } } } }));
  await page.goto("/trend");
  const box = page.getByRole("region", { name: "Mã có phân kỳ" });
  await expect(box.getByRole("table", { name: "Đang chờ Confirm" })).toContainText("chờ đóng cửa trên mốc");
  await expect(box.getByRole("table", { name: "Vừa qua Confirm trong 20 phiên" })).toContainText("ngày 22/12/2026, 3 phiên trước");
  await expect(box).toContainText("Đã qua Confirm lâu hơn 20 phiên: VCB");
  const notes = box.getByTestId("notes");
  await expect(notes.locator("p").first()).toBeHidden();  // closed at first (spec 2026-12-28-gom-chu-bieu-do-design.md)
  await notes.locator("summary").click();
  await expect(notes.locator("p").first()).toBeVisible();
  await expect(notes).toContainText("Đã đo 336 lần");
  await expect(box.getByRole("link", { name: "FPT" })).toHaveAttribute("href", /khung=1W/);
  await box.getByRole("button", { name: "Đang nắm" }).click();
  await expect(box).not.toContainText("HPG");
  await expect(box).not.toContainText("VCB");  // the line of older ones follows the filter too
  await expect(box.getByRole("button", { name: "MACD tuần (1)" })).toBeVisible();
  await box.getByRole("button", { name: "Tất cả" }).click();
  await box.getByRole("button", { name: "MACD ngày (1)" }).click();
  await expect(box.getByRole("table", { name: "Đang chờ Confirm" })).toContainText("MBB");
  await expect(box.getByRole("link", { name: "MBB" })).toHaveAttribute("href", /khung=1D/);
  await expect(box).toContainText("Đã đo: phân kỳ MACD ngày không khác ngày thường rõ");
  await expect(notes).toContainText("Đã đo 373 lần");
  await box.getByRole("button", { name: "RSI tuần (0)" }).click();
  await expect(box).toContainText("Không có mã nào đang chờ.");
  await expect(notes).toContainText("RSI phải lệch hơn 2 điểm");
  await box.getByRole("button", { name: "MACD 1 giờ (1)" }).click();
  await expect(box.getByRole("table", { name: "Vừa qua Confirm trong 20 nến" })).toContainText("lúc 10:00 ngày 25/12/2026, 3 nến trước");
  await expect(box).toContainText("09:00 15/12/2026 và 14:00 23/12/2026");
  await expect(box).toContainText("Xét 57 mã đến nến 14:00 25/12/2026");
  await expect(box).toContainText("Chưa có nến giờ phiên này: TCX, VPL");
  await expect(notes).toContainText("đảo chiều 3,5%");
  await expect(notes).not.toContainText("từ 2016");
  await expect(box.getByRole("link", { name: "SSI" })).toHaveAttribute("href", /khung=1H/);
  await box.getByRole("button", { name: "MACD tuần (2)" }).click();
  await page.setViewportSize({ width: 375, height: 900 });
  const line = box.getByRole("list", { name: "Đang chờ Confirm" }).getByRole("listitem");
  await expect(line.locator("summary")).toHaveText(/^Ở đáy · còn cách 1,\d+%, chờ đóng cửa trên mốc$/);
  await line.locator("summary").click();
  await expect(line.getByText("75,00")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
