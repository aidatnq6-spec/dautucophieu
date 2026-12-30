import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Kiểm chứng quy tắc kỹ thuật (DHE Bài 01, 02, spec 2026-12-27): nothing computed yet, then a kept result.
test("each rule stands beside what usually happens, and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/history#kiem-chung");
  const box = page.getByRole("region", { name: "Kiểm chứng quy tắc kỹ thuật" });
  await expect(box).toContainText("Chưa tính lần nào");
  const o = (verdict: string, median: number, gap: number) => ({ n: 1224, windows: 128, median, usual: -0.0045, won: 0.52, usual_won: 0.47, gap, verdict, cuts: 20, clear: verdict === "none" ? 0 : 14, rose: 0.53, usual_rose: 0.52 });
  const half = (verdict: string, gap: number) => ({ n: 540, windows: 40, gap, verdict });
  await page.route("**/api/internal/history-stats/rules", (route) => route.fulfill({ json: { reason: null, month: "2026-12", tickers: 99, missing: 1, group_as_of: "2026-08-03",
    from: "2016-01-04", to: "2026-12-25", index_from: "2009-01-02", index_to: "2026-12-25", split: "2021-07-01", rules: [
      { id: "burst_chase", lesson: "Bài 01", scope: "stocks", expect: "worse", text: "Mua đuổi ngay phiên bùng nổ", h: { "20": o("opposite", 0.0047, 0.0141), "60": o("none", -0.0015, 0.0211) }, verdict: "opposite" },
      { id: "dow_up", lesson: "Bài 02", scope: "stocks", expect: "better", text: "Đỉnh và đáy cao dần thì tăng tiếp", h: { "20": o("none", -0.004, 0), "60": { ...o("none", -0.005, -0.0046), clear: 10 } }, verdict: "none",
        periods: { before: { "20": half("yes", 0.0251), "60": half("none", 0.004) }, since: { "20": half("opposite", -0.0204), "60": half("few", 0.01) } } }],
    strategies: [{ id: "hold", grew: 5.02, worst: -0.4605, changes: 0, inside: 1 }, { id: "ma20", grew: 7.59, worst: -0.3027, changes: 405, inside: 0.5862 }],
    recent_from: "2016-01-01", recent: [{ id: "hold", grew: 2.72, worst: -0.4526, changes: 0, inside: 1 }, { id: "ma20", grew: 2.29, worst: -0.1821, changes: 249, inside: 0.6147 }] } }));
  await page.reload();
  await expect(box.getByTestId("rc-lead")).toHaveText("2 quy tắc: không quy tắc nào cho kết quả như bài nói, 1 ngược lại, 1 không thấy khác biệt.");
  await expect(box.getByRole("table", { name: "Kết quả từng quy tắc" }).getByRole("row", { name: /Mua đuổi/ })).toContainText("Ngược lại");
  await expect(box.getByRole("table", { name: "Kết quả từng quy tắc" })).toContainText("giá cao hơn 53% số lần, thường 52%");
  await expect(box.getByRole("table", { name: "Theo xu hướng so với mua rồi giữ" })).toContainText("5,02");
  await expect(box.getByRole("table", { name: "Theo xu hướng so với mua rồi giữ" }).getByRole("row", { name: /MA20/ })).toContainText("từ 2016: 2,29");
  await expect(box.getByTestId("rc-ways")).toContainText("Không cách nào hơn mua rồi giữ");
  const table = box.getByRole("table", { name: "Kết quả từng quy tắc" });
  await expect(table.locator("tbody tr")).toHaveCount(1);  // the clear one: the rest is hidden at first (28/12/2026)
  await expect(box.getByTestId("rc-hidden")).toContainText("Đang ẩn 1 trong 2 quy tắc");
  await expect(table).toContainText("rõ ở 14/20 cách chia");
  await box.getByRole("button", { name: "Tất cả (2)" }).click();
  await expect(table.getByRole("row", { name: /cao dần/ })).toContainText("Không thấy");
  await expect(box.getByTestId("rc-hidden")).toHaveCount(0);
  await expect(box.getByTestId("rc-periods")).toContainText("Tách ở 7/2021: 1 quy tắc cho hai kết quả rõ mà trái nhau");
  await box.getByRole("button", { name: "Hai giai đoạn trái nhau (1)" }).click();
  await expect(table.locator("tbody tr")).toHaveCount(1);
  await expect(table.getByRole("row", { name: /cao dần/ })).toContainText("trước 7/2021: +2,5%, rõ");
  await expect(table.getByRole("row", { name: /cao dần/ })).toContainText("từ 7/2021: −2,0%, rõ");
  await expect(table.getByRole("row", { name: /cao dần/ })).toContainText("từ 7/2021: chưa đủ lần");
  await expect(table.getByRole("row", { name: /cao dần/ })).toContainText("hai giai đoạn trái nhau");
  await expect(box.getByTestId("rc-near")).toContainText("1 quy tắc sát ngưỡng: 1 đang ghi là không thấy.");
  await box.getByRole("button", { name: "Sát ngưỡng (1)" }).click();
  await expect(table.locator("tbody tr")).toHaveCount(1);
  await expect(table.getByRole("row", { name: /cao dần/ })).toContainText("sát ngưỡng, dễ đổi");
  if (process.env.SHOT_NEAR) await box.screenshot({ path: process.env.SHOT_NEAR });
  await box.getByRole("button", { name: "Có kết quả rõ (1)" }).click();
  await box.getByRole("button", { name: "Bài 02" }).click();
  await expect(box.getByTestId("rc-hidden")).toHaveText("Không quy tắc nào của bài này cho kết quả rõ; 1 quy tắc đang ẩn.");
  await box.getByRole("button", { name: "Tất cả (1)" }).click();
  await expect(box.getByRole("table", { name: "Kết quả từng quy tắc" }).getByRole("row", { name: /Mua đuổi/ })).toHaveCount(0);
  await box.getByText("Cách tính").click();
  await expect(box).toContainText("1 mã không đọc được giá");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
