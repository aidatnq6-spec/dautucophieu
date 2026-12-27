import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Quản trị rủi ro danh mục (My Portfolio buổi 6): the synthetic owner; the sums have their own tests.
test.describe.configure({ mode: "serial" });
test.beforeEach(async ({ context, page }) => { await signIn(context); await page.setViewportSize({ width: 375, height: 900 }); });
const wide = (page: import("@playwright/test").Page) => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);

test("a risk is marked, moves to another cell and is taken off", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/macro#tat-ca");
  const box = page.getByRole("region", { name: "Sổ rủi ro" });
  await box.getByRole("button", { name: "Ghi một rủi ro" }).click();
  await box.getByRole("button", { name: "Lưu rủi ro" }).click();
  await expect(box.getByRole("alert")).toContainText("Ghi tên rủi ro");
  await box.getByLabel("Rủi ro", { exact: true }).fill("Mỹ hạ cánh cứng");
  await box.getByLabel("Theo đèn tín hiệu").selectOption({ label: "Giá dầu WTI" });
  await box.getByLabel("Nếu xảy ra, bạn làm gì").fill("đổi sang mã beta thấp");
  await box.getByRole("button", { name: "Lưu rủi ro" }).click();
  await expect(box.getByRole("article", { name: "Ô Chuyển giao" })).toContainText("Việc sẽ làm: đổi sang mã beta thấp");
  await box.getByRole("button", { name: "Chấm lại Mỹ hạ cánh cứng" }).click();
  await box.getByLabel("Khả năng xảy ra").selectOption("1");
  await box.getByRole("button", { name: "Lưu rủi ro" }).click();
  await expect(box.getByRole("article", { name: "Ô Tránh" })).toContainText("Chuyển từ ô Chuyển giao sang ô Tránh");
  expect(await wide(page)).toBeLessThanOrEqual(0);
  if (process.env.SHOT) await box.screenshot({ path: process.env.SHOT.replace(".png", "-risk.png") });
  page.once("dialog", (d) => void d.accept());
  await box.getByRole("button", { name: "Xóa Mỹ hạ cánh cứng" }).click();
  await expect(box.getByText("Đã xóa.")).toBeVisible();
});

test("every weight is tried at once beside only changing the cash, and the account has its limit", async ({ page }) => {
  await seedOwner(page);
  const col = { cash: "0.0000", count: 2, beta: "1.37", missing: [], twins: 1, pairs: 1, volatility: "0.3051", index_correlation: "0.88", fall: "0.2500", grew: "0.1000" };
  await page.route("**/api/internal/portfolio-links", (r) => r.fulfill({ json: { count: 1, size: "few", effective: "1.0", short: [], pairs: [], volatility: null, sectors: [], market_volatility: "0.1910", kinds: {}, unpriced: [], groups: { groups: {} },
    beta: { portfolio: "0.90", level: "low", missing: [], rows: [{ symbol: "FPT", weight: "1.0000", beta: "0.90", measured: false, part: "0.90", level: "low", volatility: "0.2900", index_correlation: "0.61" }] } } }));
  await page.route("**/api/internal/portfolio-links/plan", (r) => r.fulfill({ json: { total: "100000000", now: col, plan: { ...col, cash: "0.2800", beta: "0.95", volatility: "0.2112" }, cash_only: { ...col, cash: "0.2800", beta: "0.99", volatility: "0.2197" },
    orders: [{ symbol: "AAA", before: "0.6000", after: "0.3000", money: "-30000000" }, { symbol: "BBB", before: "0.4000", after: "0.4200", money: "2000000" }], cost: { sold: "30000000", bought: "2000000", tax: "30000", fee: "48000" },
    cash_cost: { sold: "28000000", bought: "0", tax: "28000", fee: "42000" }, short: [], cash_negative: false, span: { from: "2023-12-25", to: "2026-12-25", sessions: 749, index_fall: "0.1900", index_grew: "0.4000" } } }));
  await page.goto("/portfolio#tat-ca");
  const box = page.getByRole("region", { name: "Cấu trúc danh mục" });
  await box.getByRole("button", { name: "Mở bảng tỷ trọng" }).click();
  await expect(box.getByLabel("Tỷ trọng mới AAA")).toHaveValue("60,0");
  await box.getByLabel("Tỷ trọng mới AAA").fill("70");
  await expect(box.getByTestId("rs-cash")).toContainText("vượt 100%");
  await box.getByLabel("Tỷ trọng mới AAA").fill("30");
  await box.getByLabel("Tỷ trọng mới BBB").fill("42");
  await expect(box.getByTestId("rs-cash")).toContainText("tiền mặt: 28,0%");
  await box.getByRole("button", { name: "So sánh" }).click();
  await expect(box.getByTestId("rs-worth")).toContainText("Chỉ đổi mức tiền mặt đã giảm 8,5 điểm phần trăm");
  await expect(box.getByRole("table", { name: "So sánh ba cách" }).getByRole("row", { name: /Beta cả tài khoản/ })).toContainText("0,99");
  const fall = page.getByRole("region", { name: "Ngưỡng giảm của cả danh mục" });
  await fall.getByLabel("Ngưỡng giảm từ đỉnh (%)").fill("2");
  await fall.getByRole("button", { name: "Lưu ngưỡng" }).click();
  await expect(fall.getByRole("alert")).toContainText("từ 5% đến 60%");
  await fall.getByLabel("Ngưỡng giảm từ đỉnh (%)").fill("12,5");
  await fall.getByRole("button", { name: "Lưu ngưỡng" }).click();
  await expect(fall.getByText("Đã lưu ngưỡng.")).toBeVisible();
  expect(await wide(page)).toBeLessThanOrEqual(0);
  if (process.env.SHOT) { await box.screenshot({ path: process.env.SHOT.replace(".png", "-plan.png") }); await fall.screenshot({ path: process.env.SHOT.replace(".png", "-fall.png") }); }
});

test("the market's flat run stands beside what was turned over", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/process#ket-qua");
  const box = page.getByRole("region", { name: "Ngồi yên khi thị trường đi ngang" });
  await expect(box.getByTestId("sw-run")).toContainText("VN-Index nằm giữa");
  expect(await wide(page)).toBeLessThanOrEqual(0);
  if (process.env.SHOT) await box.screenshot({ path: process.env.SHOT.replace(".png", "-side.png") });
});
