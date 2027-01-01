import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

test.beforeEach(async ({ context }) => signIn(context));

const g = (group: string, buys: number, median: number, loss30: number) => ({ group, buys, median, up50: 0.2, loss30 });
const once = { days: 9, groups: [g("under30", 1929, 0.1468, 0.1306), g("from30", 738, 0.0881, 0.2764), g("from50", 165, -0.0908, 0.5515)] };
const spread = { days: 40, groups: [g("under30", 7836, 0.098, 0.1588), g("from30", 3718, 0.0787, 0.2539), g("from50", 2174, 0.1669, 0.3234)] };

test("the three groups are shown for both ways of buying, and fit a phone", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.route("**/api/internal/history-stats/deep-stocks", (route) => route.fulfill({ json: { reason: null, from: "2013-01-02", date: "2026-12-31", index: -0.1805, once, spread, deeper_loses_more: true,
    falls: [{ date: "2022-05-09", index: -0.1694, groups: once.groups }], waiting: ["2026-03-23", "2026-11-26"] } }));
  await page.goto("/history");
  const box = page.getByRole("region", { name: "Mã đã rơi sâu thì sau đó ra sao" });
  await expect(box.getByTestId("ds-record")).toContainText("Rơi càng sâu thì càng hay mất thêm từ 30%");
  await expect(box.getByTestId("ds-quality")).toContainText("ROE cao hoặc ít nợ vay chưa thấy giúp tránh mất thêm (đo ngày 01/01/2027");
  const rows = box.getByRole("table", { name: "Ba nhóm theo hai cách mua" }).locator("tbody tr");
  await expect(rows).toHaveCount(6);
  await expect(rows.nth(2)).toContainText("−9%");
  await expect(rows.nth(5)).toContainText("32%");
  await box.getByText("Từng đợt, mua một lần (1)").click();
  await expect(box.getByRole("table", { name: "Ba nhóm theo từng đợt" })).toContainText("09/05/2022");
  await expect(box).toContainText("23/03/2026, 26/11/2026");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("a ticker's page says how far it is under its year's high and what its group went through", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.route("**/api/internal/history-stats/deep-stocks/*", (route) => route.fulfill({ json: { reason: null, date: "2026-12-31", fall: -0.352, group: "from30", index: -0.1805, loss30: 0.2764, buys: 738 } }));
  await page.goto("/research/FPT");
  const line = page.getByRole("region", { name: "Thông tin nhanh" }).getByTestId("deep-line");
  await expect(line).toContainText("Thấp hơn đỉnh 1 năm 35,2%");
  await expect(line).toContainText("28% số lượt mua ở nhóm này có lúc mất thêm từ 30%");
  await line.getByRole("link", { name: "Mã đã rơi sâu thì sau đó ra sao" }).click();
  await expect(page.getByRole("region", { name: "Mã đã rơi sâu thì sau đó ra sao" })).toBeVisible();
});
