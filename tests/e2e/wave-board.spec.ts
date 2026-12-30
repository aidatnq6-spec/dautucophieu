import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Chờ vượt đỉnh sóng 1 (spec 2026-12-28-song-elliott-design.md, bước 2).
test("the tickers waiting to pass the first wave's high are listed, one line when nobody is, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 1280, height: 900 });
  const row = { symbol: "FPT", close: 74, state: "waiting", before: { t: "2026-09-10", price: 78 }, regained: 0.833, start: { t: "2026-10-01", price: 60 }, top: { t: "2026-10-20", price: 75 }, low: { t: "2026-11-02", price: 63 }, given: 0.8, gap: 0.0135, passed: null, sessions: null, fell: false };
  let body: object = { date: "2026-12-25", checked: 58, missing: ["TCX"], held: ["FPT"], waiting: [row], passed: [{ ...row, symbol: "HPG", state: "passed", regained: 1.2, gap: -0.01, passed: "2026-12-22", sessions: 3 }] };
  await page.route("**/api/internal/trend/waves", (route) => route.fulfill({ json: body }));
  await page.goto("/trend");
  const box = page.getByRole("region", { name: "Chờ vượt đỉnh sóng 1" });
  await expect(box.getByRole("table", { name: "Đang chờ vượt" })).toContainText("chờ đóng cửa trên 75,00");
  await expect(box.getByRole("table", { name: "Đang chờ vượt" })).toContainText("83%, chưa cân bằng");
  await expect(box.getByRole("table", { name: "Vừa vượt trong 20 phiên" })).toContainText("120%, đã cân bằng");
  await expect(box.getByRole("table", { name: "Vừa vượt trong 20 phiên" })).toContainText("ngày 22/12/2026, 3 phiên trước");
  await expect(box).toContainText("từ giữa 2021 không còn rõ");
  await expect(box.getByRole("link", { name: "FPT" })).toHaveAttribute("href", /khung=1D/);
  if (process.env.SHOT_WAVES) await box.screenshot({ path: process.env.SHOT_WAVES });
  await box.getByRole("button", { name: "Đang nắm" }).click();
  await expect(box).not.toContainText("HPG");
  await page.setViewportSize({ width: 375, height: 900 });
  const line = box.getByRole("list", { name: "Đang chờ vượt" }).getByRole("listitem");
  await line.locator("summary").click();
  await expect(line.getByText("63,00")).toBeVisible();
  if (process.env.SHOT_WAVES) await box.screenshot({ path: process.env.SHOT_WAVES.replace(".png", "-phone.png") });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  body = { ...body, waiting: [], passed: [] };
  await page.reload();
  await expect(box).toContainText("Hôm nay không có mã nào đang chờ");
  await expect(box.getByRole("button", { name: "Đang nắm" })).toHaveCount(0);
});
