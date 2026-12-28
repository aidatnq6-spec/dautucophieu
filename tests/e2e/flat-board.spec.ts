import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Mã đang đi ngang (DHE Bài 09, spec 2026-12-27).
test("the tickers going nowhere are listed with their changes of side, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 1280, height: 900 });
  const row = { symbol: "FPT", close: 100, flat: true, kept: 0.031, change: 0.012, low: 95, high: 108, sessions: 12, week_changes: 5 };
  await page.route("**/api/internal/trend/flat", (route) => route.fulfill({ json: { date: "2026-12-25", checked: 59, short: ["TCX"], missing: [], held: ["FPT"], rows: [row, { ...row, symbol: "HPG", week_changes: 1 }] } }));
  await page.goto("/trend");
  const box = page.getByRole("region", { name: "Mã đang đi ngang" });
  await expect(box).toContainText("2 trong 59 mã xét được đang đi ngang");
  await expect(box.getByRole("row", { name: /FPT/ })).toContainText("5 lần");
  await expect(box).toContainText("Chưa đủ 60 phiên: TCX");
  const notes = box.getByTestId("notes");
  await expect(notes.locator("p").first()).toBeHidden();  // closed at first (spec 2026-12-28-gom-chu-bieu-do-design.md)
  await notes.locator("summary").click();
  await expect(notes.locator("p").first()).toBeVisible();
  await expect(notes).toContainText("Đã đo 3.752 lần");
  await box.getByRole("button", { name: "Đang nắm" }).click();
  await expect(box.getByRole("table")).not.toContainText("HPG");
  // Narrow screen: one line per ticker, the rest on a tap (spec 2026-12-28-mot-dong-moi-ma-design.md).
  await page.setViewportSize({ width: 375, height: 900 });
  await expect(box.getByRole("table")).toHaveCount(0);
  const fpt = box.getByRole("listitem").filter({ hasText: "FPT" });
  await expect(fpt.locator("summary")).toHaveText("60 phiên +1,2% · kéo dài 12 phiên");
  await expect(fpt.getByText("trong 12 tuần")).toBeHidden();
  await fpt.locator("summary").click();
  await expect(fpt.getByText("trong 12 tuần")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
