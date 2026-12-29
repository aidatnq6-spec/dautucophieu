import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Độ trễ khi xác nhận đỉnh, đáy VN-Index (DHE Bài 09, spec 2026-12-27).
test("each way shows how late it told the large turns, and the block fits a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  const ids = ["week_ma10", "week_order", "macd_week", "ma50_200", "macd_month"], spread = { count: 5, ok: 4, late: 0, before: 1, months: 6.7, moved: 0.4156 };
  const told = { state: "ok", on: "2020-11-30", months: 8.2, moved: 0.5216, left: 0.5239 };
  await page.route("**/api/internal/history-stats/delay", (route) => route.fulfill({ json: { reason: null, date: "2026-12-25", turn: 0.25,
    rows: [{ kind: "low", on: "2020-03-24", close: 659.21, next: "2022-01-06", ways: Object.fromEntries(ids.map((i) => [i, i === "ma50_200" ? { state: "late" } : told])) }],
    ways: Object.fromEntries(ids.map((i, k) => [i, { low: spread, high: spread, changes: 132 - k * 20 }])) } }));
  await page.goto("/history#chu-ky");
  const box = page.getByRole("region", { name: "Độ trễ khi xác nhận đỉnh, đáy VN-Index" });
  await expect(box.getByRole("table")).toContainText("chậm 6,7 tháng, đã +41,6%");
  await expect(box).toContainText("đổi bên so với MA10 tuần 132 lần");
  await box.getByText("Xem từng đỉnh, đáy (1)").click();
  await expect(box).toContainText("chưa kịp báo thì đã đảo chiều");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
