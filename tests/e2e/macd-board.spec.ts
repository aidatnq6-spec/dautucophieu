import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Mã có phân kỳ MACD tuần (DHE cao cấp, Bài 02, spec 2026-12-28).
test("the tickers waiting for Confirm and just past it are listed, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  const point = { t: "2026-08-03", on: "2026-08-05", price: 21, macd_t: "2026-08-10", macd: -1.2 };
  const row = { symbol: "FPT", close: 74, gap: 0.0135, kind: "low", known: "2026-10-20", passed: null, passed_t: null, points: [point, { ...point, on: "2026-10-07" }], confirm: { t: "2026-08-31", on: "2026-09-03", price: "75.00" } };
  await page.route("**/api/internal/trend/macd-divergences", (route) => route.fulfill({ json: { date: "2026-12-25", checked: 58, older: ["VCB"], missing: ["TCX"], held: ["FPT"], waiting: [row],
    passed: [{ ...row, symbol: "HPG", kind: "high", passed: "2026-12-22", passed_t: "2026-12-21", sessions: 3 }] } }));
  await page.goto("/trend");
  const box = page.getByRole("region", { name: "Mã có phân kỳ MACD tuần" });
  await expect(box.getByRole("table", { name: "Đang chờ Confirm" })).toContainText("chờ đóng cửa trên mốc");
  await expect(box.getByRole("table", { name: "Vừa qua Confirm trong 20 phiên" })).toContainText("ngày 22/12/2026, 3 phiên trước");
  await expect(box).toContainText("Đã qua Confirm lâu hơn 20 phiên: VCB");
  const notes = box.getByTestId("notes");
  await expect(notes.locator("p").first()).toBeHidden();  // closed at first (spec 2026-12-28-gom-chu-bieu-do-design.md)
  await notes.locator("summary").click();
  await expect(notes.locator("p").first()).toBeVisible();
  await expect(notes).toContainText("Đã đo 336 lần");
  await box.getByRole("button", { name: "Đang nắm" }).click();
  await expect(box).not.toContainText("HPG");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
