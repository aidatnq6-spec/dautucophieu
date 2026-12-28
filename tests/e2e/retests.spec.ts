import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Thử lại đáy (DHE Bài 08, spec 2026-12-27).
test("a quiet return to a deep low is listed with its two levels, and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  const row = { symbol: "FPT", state: "waiting", low: { price: 100, on: "2026-06-01" }, top: { price: 120, on: "2026-08-03" }, test: { price: 98, on: "2026-10-05" }, out: null, close: 108, to_top: 0.1111, to_test: -0.0926, volume_share: 0.52 };
  await page.route("**/api/internal/trend/retests", (route) => route.fulfill({ json: { date: "2026-12-25", recent: 20, checked: 59, missing: [], loud: 3, unread: ["MBB"], held: ["FPT"],
    rows: [row, { ...row, symbol: "HPG", state: "lost", out: "2026-12-21" }] } }));
  await page.goto("/trend");
  const box = page.getByRole("region", { name: "Thử lại đáy khối lượng thấp" });
  await expect(box.getByRole("table")).toContainText("Đang chờ: vượt đỉnh hồi cần tăng 11,1%");
  await expect(box).toContainText("3 mã khác có hình giá tương tự");
  await expect(box).toContainText("Chưa đọc được khối lượng nên không xét: MBB");
  const notes = box.getByTestId("notes");
  await expect(notes.locator("p").first()).toBeHidden();  // closed at first (spec 2026-12-28-gom-chu-bieu-do-design.md)
  await notes.locator("summary").click();
  await expect(notes.locator("p").first()).toBeVisible();
  await expect(notes).toContainText("92 lần thủng đáy vừa thử");
  await box.getByRole("button", { name: "Đang nắm" }).click();
  await expect(box.getByRole("table")).not.toContainText("HPG");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
