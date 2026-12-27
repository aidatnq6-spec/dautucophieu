import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Thực hành quản trị danh mục (My Portfolio buổi 5): the synthetic owner; the sums have their own tests.
test.describe.configure({ mode: "serial" });
test.beforeEach(async ({ context, page }) => { await signIn(context); await page.setViewportSize({ width: 375, height: 900 }); });
const wide = (page: import("@playwright/test").Page) => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);

test("the owner's bands of VN-Index are kept and the falls are told", async ({ page }) => {
  await seedOwner(page);
  await page.route("**/api/internal/index-zones/falls", (r) => r.fulfill({ json: { after: 120, stocks: 100, rows: [{ date: "2022-05-13", index_level: "1182.77", low: "-0.0424", high: "-0.2105", index: "-0.1260", count: 30,
    bottom: { date: "2022-11-15", index_level: "911.90", low: "0.1371", high: "0.6574", index: "0.1687", count: 31 } }] } }));
  await page.goto("/allocation");
  const box = page.getByRole("region", { name: "Kịch bản VN-Index của bạn" });
  await expect(box.getByTestId("iz-falls")).toContainText("thua nhóm beta thấp 1/1 lần");
  while (await box.getByRole("button", { name: /^Bỏ vùng/ }).count()) await box.getByRole("button", { name: /^Bỏ vùng/ }).first().click();
  await box.getByLabel("Vùng 1: từ mức điểm").fill("1.500");
  await box.getByLabel("Vùng 1: tỷ lệ cổ phiếu (%)").fill("60");
  await box.getByRole("button", { name: "Lưu các vùng" }).click();
  await expect(box.getByRole("alert")).toContainText("Vùng 2: tỷ lệ");
  await box.getByLabel("Vùng 2: tỷ lệ cổ phiếu (%)").fill("90");
  await box.getByLabel("Vùng 2: vì sao").fill("định giá rẻ");
  await box.getByRole("button", { name: "Lưu các vùng" }).click();
  await expect(box.getByText("Đã lưu.")).toBeVisible();
  await page.reload();
  await expect(box.getByLabel("Vùng 1: từ mức điểm")).toHaveValue("1.500");
  await expect(box.getByLabel("Vùng 2: vì sao")).toHaveValue("định giá rẻ");
  expect(await wide(page)).toBeLessThanOrEqual(0);
  if (process.env.SHOT) await box.screenshot({ path: `${process.env.SHOT}-zones.png` });
});

test("a stock held has two prices with what to do, and the months name who carried", async ({ page }) => {
  await seedOwner(page);
  await page.route("**/api/internal/portfolio-links", (r) => r.fulfill({ json: { count: 1, size: "few", effective: "1.0", short: [], pairs: [], volatility: null, sectors: [], market_volatility: "0.1910", kinds: { FPT: ["profit_growth"] }, unpriced: [], groups: { groups: {} },
    beta: { portfolio: "0.90", level: "low", missing: [], rows: [{ symbol: "FPT", weight: "1.0000", beta: "0.90", measured: false, part: "0.90", level: "low", volatility: "0.2900", index_correlation: "0.61" }] } } }));
  await page.route("**/api/internal/portfolio-links/turns", (r) => r.fulfill({ json: { months: [{ month: "2026-12", missing: [], total: "8000000", best: { symbol: "AAA", gain: "9000000" }, worst: { symbol: "BBB", gain: "-1000000" }, rose: 1, held: 2 }],
    stocks: [{ symbol: "AAA", gain: "9000000" }, { symbol: "BBB", gain: "-1000000" }], leaders: ["AAA"], top_share: "1.0000" } }));
  await page.goto("/portfolio#tat-ca");
  const box = page.getByRole("region", { name: "Cấu trúc danh mục" });
  await expect(box.getByRole("table", { name: "Hồ sơ rủi ro từng mã" }).getByRole("row", { name: /FPT/ })).toContainText("Beta thấp");
  await box.getByRole("button", { name: "Đặt hai mức FPT" }).click();
  await box.getByLabel("Tăng tới (đồng)", { exact: true }).fill("900000");
  await box.getByLabel("Khi tăng tới thì làm gì").fill("chốt một phần");
  await box.getByRole("button", { name: "Lưu hai mức" }).click();
  await expect(box.getByRole("table", { name: "Hai mức giá của từng mã" })).toContainText("900.000 đ: chốt một phần");
  await expect(page.getByTestId("st-lone")).toContainText("100,0% phần lãi đến từ riêng AAA");
  expect(await wide(page)).toBeLessThanOrEqual(0);
  if (process.env.SHOT) await box.screenshot({ path: `${process.env.SHOT}-links.png` });
});

test("the lesson's samples show, and one of the owner's own is kept and deleted", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/process#mau");
  const box = page.getByRole("region", { name: "Danh mục mẫu để đối chiếu" });
  const table = box.getByRole("table", { name: "Các danh mục mẫu" });
  await expect(table.getByRole("row", { name: /1A: tăng trưởng lợi nhuận/ })).toBeVisible();
  await box.getByLabel("Tên danh mục mẫu").fill("Thử hai mã");
  await box.getByLabel("Bắt đầu từ ngày").fill("2026-01-05");
  await box.getByLabel("Các mã và phần trăm").fill("FPT 60; MBB 30");
  await box.getByRole("button", { name: "Lưu danh mục mẫu" }).click();
  await expect(box.getByRole("alert")).toContainText("hiện là 90,0");
  await box.getByLabel("Các mã và phần trăm").fill("FPT 60; MBB 40");
  await box.getByRole("button", { name: "Lưu danh mục mẫu" }).click();
  await expect(table.getByRole("row", { name: /Thử hai mã/ })).toContainText("FPT, MBB");
  expect(await wide(page)).toBeLessThanOrEqual(0);
  if (process.env.SHOT) await box.screenshot({ path: `${process.env.SHOT}-models.png` });
  await box.getByText("Thử hai mã", { exact: true }).last().click();
  page.once("dialog", (d) => void d.accept());
  await box.getByRole("button", { name: /^Xóa/ }).last().click();
  await expect(table.getByRole("row", { name: /Thử hai mã/ })).toHaveCount(0);
});
