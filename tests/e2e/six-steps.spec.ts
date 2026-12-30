import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Sáu bước trước khi mua (DHE Bài 09, spec 2026-12-27).
test("the steps of a ticker are read, a strategy is chosen and kept in Nhật ký, and it fits a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.route("**/api/internal/trend/steps/FPT", (route) => route.fulfill({ json: { symbol: "FPT", steps: { on: "2026-12-25", close: 100, above: { level: 110, on: "2026-11-02", away: 0.1 },
    below: { level: 98, on: "2026-10-01", away: -0.02 }, room: 0.1224, week: "down", week_on: "2026-12-21", dow: "down", macd_week: "pos_down",
    signs: { week_down: true, under_ma50: true, near_low: true, narrow: true }, count: 4, unknown: 0,
    over: { level: 97, level_on: "2026-10-12", on: "2026-12-24", ago: 1 },
    flat: { flat: true, kept: 0.03, change: 0.01, low: 95, high: 108, sessions: 9, week_changes: 4 } } } }));
  const rule = (id: string, text: string, common: boolean) => ({ id, text, lesson: "Bài 05", way: "worse", as_told: true, state: true, gaps: { "20": -0.0103 }, matched: common ? 40 : 3, common });
  await page.route("**/api/internal/trend/clear-rules/FPT", (route) => route.fulfill({ json: { reason: null, symbol: "FPT", of: 59, candles: true, thin: false,
    rules: { low_near: rule("low_near", "Giá trong 3% trên đáy cũ", false), ma50_below: rule("ma50_below", "Giá dưới MA50 thì giảm tiếp", true) },
    matches: [{ id: "low_near", ago: 0, on: "2026-12-25" }, { id: "ma50_below", ago: 0, on: "2026-12-25" }] } }));
  await page.goto("/trend#tra-ma");
  const box = page.getByRole("region", { name: "Sáu bước trước khi mua" });
  await box.getByLabel("Mã cần xem").fill("fpt");
  await box.getByRole("button", { name: "Xem" }).click();
  await expect(box).toContainText("4/4 dấu hiệu xấu");
  await expect(box).toContainText("Đang đi ngang: 60 phiên qua giá đổi +1,0%");
  await expect(box).toContainText("Ứng dụng không tự kết luận");
  const own = box.getByRole("group", { name: "Quy tắc có kết quả rõ của FPT" });
  await expect(own).toContainText("Giá trong 3% trên đáy cũ");
  await expect(own).toContainText("khớp 1 quy tắc mà từ nửa trong 59 mã theo dõi");
  await expect(own).not.toContainText("MA50");
  await box.getByRole("button", { name: "Lưu nhận định vào Nhật ký" }).click();
  await expect(box).toContainText("Chọn khung thời gian và chiến lược");
  await box.getByLabel("Khung thời gian").selectOption("week");
  await expect(box).not.toContainText("Vừa đóng cửa vượt đỉnh cũ");
  await box.getByLabel("Chiến lược").selectOption("wait_buy");
  await expect(box).toContainText("Vừa đóng cửa vượt đỉnh cũ 97,00 (24/12/2026, 1 phiên trước)");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByLabel("Chiến lược").selectOption("stay_out");
  await expect(box).not.toContainText("Vừa đóng cửa vượt đỉnh cũ");
  await box.getByLabel("Vì sao").fill("Chờ hết giảm (sáu bước)");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("button", { name: "Lưu nhận định vào Nhật ký" }).click();
  await expect(box).toContainText("Đã lưu nhận định vào Nhật ký");
  await page.goto("/journal");
  const entry = page.getByRole("article").filter({ hasText: "Chờ hết giảm (sáu bước)" });
  await expect(entry).toContainText("Nhận định");
  await expect(entry).toContainText("Kết luận: Đứng ngoài, khung Tuần (trung hạn)");
  await expect(entry).toContainText(/Từ đó tới nay|không so được/);
  const after = page.getByRole("region", { name: "Các Nhận định và giá sau đó" });
  await expect(after.getByRole("row", { name: /Đứng ngoài/ })).toContainText("chưa có");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
