import { expect, test, type Page } from "@playwright/test";
import { call, seedOwner, signIn } from "./helpers";

test.beforeEach(async ({ context }) => signIn(context));

const tab = (page: Page, name: string) => page.getByRole("tablist", { name: "Các phần của Mùa báo cáo" }).getByRole("tab", { name, exact: true });

test("the season page lists results, sectors and a review for a held ticker that is kept", async ({ page }) => {
  await seedOwner(page);  // holds FPT
  await page.goto("/");
  await page.getByRole("navigation", { name: "Điều hướng chính" }).getByRole("link", { name: "Mùa báo cáo" }).click();
  await expect(page).toHaveURL(/\/earnings$/);
  await expect(page.getByTestId("ew-FPT")).toContainText("đang nắm");  // the synthetic FPT stops at Q4/2025; the banks have Q3/2026
  await expect(page.getByRole("region", { name: "Rà luận điểm sau báo cáo" })).toBeVisible();  // on the first tab, right after who is awaited
  const results = page.getByRole("region", { name: "Kết quả từng mã" });
  await expect(results).toBeHidden();
  await tab(page, "Kết quả").click();
  await expect(page).toHaveURL(/#ket-qua$/);
  await expect(results.getByRole("heading", { level: 2 })).toContainText("mã đã có báo cáo");
  await expect(results.getByTestId("er-VCB")).toBeVisible();
  await expect(results.getByTestId("er-FPT")).toHaveCount(0);  // not out: listed once, under Tiến độ
  await tab(page, "Ngành & dòng tiền").click();
  await expect(page.getByRole("region", { name: "Tăng trưởng theo ngành" }).getByRole("table")).toBeVisible();
  await expect(page.getByRole("region", { name: "Lợi nhuận và dòng tiền" })).toBeVisible();
});

test("a held ticker that has reported gets a review, saved on the server", async ({ page }) => {
  await seedOwner(page);
  // the page's first answer is made to show FPT as reported; the review itself goes to the server and comes back in the history
  await page.route("**/api/internal/earnings", async (route) => {
    if (route.request().method() !== "GET") return route.continue();
    try {
      const response = await route.fetch();
      const body = await response.json();
      await route.fulfill({ response, json: { ...body, rows: body.rows.map((r: { symbol: string }) => (r.symbol === "FPT" ? { ...r, reported: true, yoy: "0.1000" } : r)) } });
    } catch { /* the page moved on */ }
  });
  await page.goto("/earnings#ra-soat");  // as Việc cần xem links to it
  const review = page.getByRole("region", { name: "Rà luận điểm sau báo cáo" });
  const row = review.getByTestId("rv-FPT");
  await expect(row).toContainText(/chưa rà|đã rà/);  // the e2e store persists between runs
  const note = `chờ quý 4 (${Date.now()})`;
  await row.getByLabel("Kết luận FPT", { exact: true }).selectOption({ label: "Theo dõi thêm" });
  await row.getByLabel("Ghi chú FPT", { exact: true }).fill(note);
  await row.getByRole("button", { name: "Lưu kết luận FPT" }).click();
  await expect(review.getByText(/Các lần rà trước/)).toBeVisible();
  await expect.poll(async () => (await (await call(page, "GET", "earnings")).json()).reviews.find((r: { symbol: string }) => r.symbol === "FPT")?.note).toBe(note);
});

test("the season page adds no sideways scroll at 375px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/earnings#tat-ca");
  await expect(page.getByRole("region", { name: "Kết quả từng mã" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Lợi nhuận từ công ty liên kết" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("on a phone a result card is short, and shows every figure when asked", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/earnings#ket-qua");
  const card = page.getByTestId("er-VCB");
  await expect(card.locator('[data-label="So cùng kỳ"]')).toBeVisible();
  await expect(card.locator('[data-label="Số lên ngày"]')).toBeHidden();
  expect((await card.boundingBox())!.height).toBeLessThan(160);
  await page.getByLabel("Hiện đủ số trên mỗi thẻ").check();
  await expect(card.locator("td:visible")).toHaveCount(await card.locator("td").count());
  await page.setViewportSize({ width: 1440, height: 900 });  // the wide table always has every column, and no such choice
  await expect(page.getByLabel("Hiện đủ số trên mỗi thẻ")).toBeHidden();
  await expect(card.locator('[data-label="Số lên ngày"]')).toBeVisible();
});

test("in the fourth-quarter season the page says who is awaited, what is new and which labels changed", async ({ page }) => {
  await seedOwner(page);
  await page.route("**/api/internal/earnings", async (route) => {
    const response = await route.fetch(), body = await response.json();
    const row = body.rows.find((r: { symbol: string }) => r.symbol === "FPT"), other = { ...row, symbol: "AAA", review: null, broken: [], labels: { on: [], off: [], reason: null }, reported: true, posted: "2027-01-20" };
    const many = Array.from({ length: 14 }, (_, i) => ({ symbol: `W${String(i).padStart(2, "0")}`, held: false, posted_ago: "2026-01-30", overdue: false }));
    const labels = { on: [{ id: "a", label: "Phải thu tăng nhanh hơn doanh thu", detail: "Năm 2026: +40%" }], off: [{ id: "b", label: "Khả năng trả lãi thấp", detail: "Năm 2026: 6 lần" }], reason: null };
    await route.fulfill({ response, json: { ...body, quarter: "2026-Q4", label: "Q4/2026", label_ago: "Q4/2025", with_labels: true, fresh: ["FPT"], reported: 2, watched: 4, review_order: ["FPT", "AAA"],
      waiting: [{ symbol: "BBB", held: true, posted_ago: "2026-01-22", overdue: true }, ...many, { symbol: "CCC", held: false, posted_ago: null, overdue: false }],
      rows: [other, { ...row, reported: true, review: null, posted: "2027-01-30", broken: ["Lỗ so với giá vốn (10%)"], labels }] } });
  });
  await page.goto("/earnings");
  const progress = page.getByRole("region", { name: "Tiến độ mùa báo cáo" });
  await expect(progress).toContainText("2/4 mã đã có báo cáo · mới trong 3 ngày: 1 mã");
  await expect(progress.getByTestId("ew-BBB")).toContainText(/đang nắm.*22\/01\/2026.*quá ngày của năm trước/);
  await expect(progress.getByTestId("ew-W10")).toBeVisible();
  await expect(progress.getByTestId("ew-CCC")).toBeHidden();  // twelve at first, the rest one press away
  await progress.getByText("Xem thêm 4 mã").click();
  await expect(progress.getByTestId("ew-CCC")).toContainText("không có ngày");
  const results = page.getByRole("region", { name: "Kết quả từng mã" });
  await tab(page, "Kết quả").click();
  await expect(results.getByTestId("er-AAA")).toContainText("không đổi");
  await results.getByLabel(/Mới trong 3 ngày/).check();
  await expect(results.getByTestId("er-AAA")).toHaveCount(0);
  await results.getByTestId("er-FPT").getByText("+1 · −1").click();
  await expect(results.getByTestId("er-FPT")).toContainText("Phải thu tăng nhanh hơn doanh thu");
  for (const width of [1440, 1280]) {  // eleven columns, with the labels opened, stay inside their frame
    await page.setViewportSize({ width, height: 900 });
    expect(await results.locator(".tablewrap").evaluate((t) => t.scrollWidth - t.clientWidth)).toBeLessThanOrEqual(0);
  }
  await tab(page, "Tiến độ & rà soát").click();
  const review = page.getByRole("region", { name: "Rà luận điểm sau báo cáo" });
  await expect(review.getByRole("row").nth(1)).toContainText(/FPT.*Lỗ so với giá vốn \(10%\).*Phải thu tăng nhanh hơn doanh thu/);
  await page.setViewportSize({ width: 375, height: 800 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
