import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Bạn lãi bao nhiêu so với chính quỹ bạn mua (spec 2026-12-26 WI buổi 4): the shared store's own answer, then a full one as the server would give it.
test("the owner's purchases are set against the fund itself and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/funds");
  const box = page.getByRole("region", { name: "Bạn lãi bao nhiêu so với chính quỹ bạn mua" });
  await expect(box).toContainText(/Chưa có lần mua quỹ nào|Tiền đã mua|chưa có mã quỹ/);
  const row = (over: object) => ({ code: "QCP", first: "2026-01-05", buys: 3, later: 1, cost: "4000000", value: "3750000", gain: "-250000", ratio: "-0.0625", nav: "10000", nav_on: "2026-11-13", stale: true, paid_first: "8000.00",
    average: "10666.67", fund: "0.2500", own: "-0.1010", gap: "-0.3510", status: "trap", ...over });
  await page.route("**/api/internal/funds/timing", (route) => route.fulfill({ json: { source: "Fmarket", no_code: 1, rows: [row({}), row({ code: "QTP", later: 0, stale: false, gain: "300000", ratio: "0.0750", fund: "0.0600", own: "0.0810", gap: "0.0210", status: "ok" }),
    row({ code: "QMN", later: 1, stale: false, cost: null, value: null, gain: null, ratio: null, paid_first: null, average: null, fund: null, own: null, gap: null, status: "too_new" })] } }));
  await page.reload();
  await expect(box.getByRole("row", { name: /QCP/ })).toContainText("quỹ tăng nhưng bạn đang lỗ");
  await expect(box.getByRole("row", { name: /QTP/ })).toContainText("hơn quỹ 2,1 điểm %");
  await expect(box.getByRole("row", { name: /QMN/ })).toContainText("chưa có NAV sau lần mua đầu");
  await expect(box).toContainText("trở đi: QCP 1 lần.");
  await expect(box).toContainText("NAV đã cũ: QCP ngày 13/11/2026.");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
