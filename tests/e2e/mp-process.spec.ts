import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Quy trình danh mục (spec 2026-12-26): the synthetic owner's ledger; the sums have their own tests.
test.beforeEach(async ({ context }) => signIn(context));
const wide = (page: import("@playwright/test").Page) => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);

test("a step is marked done, a strategy is kept and checked", async ({ page }) => {
  await seedOwner(page);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/process");
  const steps = page.getByRole("region", { name: "Bảng 8 bước" });
  await expect(steps.getByRole("row")).toHaveCount(8);  // the head is hidden on a phone
  const evaluate = steps.getByRole("row", { name: /Đánh giá hiệu quả/ });
  await expect(evaluate).toContainText("Chưa làm");
  await evaluate.getByRole("button", { name: "Đã làm hôm nay: Đánh giá hiệu quả" }).click();
  await expect(evaluate).toContainText("bạn đánh dấu");
  const plan = page.getByRole("region", { name: "Chiến lược đã chọn và việc đã làm" });
  await plan.getByRole("button", { name: "Lưu chiến lược" }).click();
  await expect(plan.getByRole("alert")).toContainText("Chọn chiến lược");
  await plan.getByLabel("Chiến lược", { exact: true }).selectOption("margin");
  await plan.getByLabel("Thời gian dành cho thị trường").selectOption("weekly");
  await plan.getByLabel("Mức giảm chịu được (% từ đỉnh)").fill("20");
  await plan.getByRole("button", { name: "Lưu chiến lược" }).click();
  await expect(plan.getByRole("list", { name: "Đối chiếu" })).toBeVisible();
  await page.reload();
  await expect(plan.getByLabel("Chiến lược", { exact: true })).toHaveValue("margin");
  expect(await wide(page)).toBeLessThanOrEqual(0);
});

test("a year's return is split only as far as the declared debt allows", async ({ page }) => {
  const year = { year: 2026, reason: null, from: "2025-12-31", to: "2026-12-25", partial: true, gain: "20000000", net: "20000000", bought: "200000000", sold: "200000000", traded: "200000000",
    average: "150000000", own: null as string | null, margin: "0.1000", turnover: "1.3333", leverage: null as string | null, portfolio_return: "0.1333", own_return: null as string | null, fast: false,
    strategy: null as string | null, debt: null as object | null, debt_problem: null, trade_days: 9 };
  const view = (v: number, y: object) => ({ versions: { debt: v, strategy: 0, steps: 0 }, years: [y], strategy: null, checks: [], steps: [] });
  const sent: object[] = [];
  await page.route("**/api/internal/process", (route) => route.fulfill({ json: view(0, year) }));
  await page.route("**/api/internal/process/debt", (route) => {
    sent.push(route.request().postDataJSON());
    return route.fulfill({ json: view(1, { ...year, own: "100000000", leverage: "1.5000", own_return: "0.2000", strategy: "leverage", debt: { average: "50000000", interest: "0" } }) });
  });
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/process");
  const box = page.getByRole("region", { name: "Lợi nhuận của bạn đến từ đâu" });
  await expect(box.getByTestId("ps-source-2026")).toContainText("Chưa khai vay ký quỹ");
  await box.getByText("Vay ký quỹ năm 2026: chưa khai").click();
  await box.getByLabel("Dư nợ bình quân trong năm (đồng)").fill("50000000");
  await box.getByLabel("Lãi vay đã trả (đồng)").fill("0");
  await box.getByRole("button", { name: "Lưu số vay 2026" }).click();
  await expect(box.getByTestId("ps-source-2026")).toHaveText("Biên lãi 10,0% × vòng quay 133,3% × đòn bẩy 150,0% = 20,0% trên vốn tự có.");
  expect(sent).toHaveLength(1);
  expect(sent[0]).toMatchObject({ year: 2026, debt: { average: "50000000", interest: "0" }, expected_version: 0 });
  expect(await wide(page)).toBeLessThanOrEqual(0);
});

test("the floor return follows the mix typed, and says when it is not 100%", async ({ page }) => {
  const y = (year: number, stocks: string) => ({ year, deposit: "0.0600", bond: "0.0800", gold: "0.1000", stocks, funds: 4, cpi: "0.0300", dividend: "0.0200", gold_keep: "0.9000" });
  const span = (year: number, own: string, gold: string | null) => ({ year, from: `${year}-10-01`, to: `${year}-12-25`, own, whole: false, layers: { deposit: "0.0100", bond: "0.0200", gold, stocks: "0.0200", funds: 3, dividend: null } });
  await seedOwner(page);
  await page.route("**/api/internal/process", async (route) => { const answer = await route.fetch(); await route.fulfill({ json: { ...await answer.json(), against_floor: [span(2026, "0.0500", "0.0500"), span(2025, "0.0500", null)] } }); });
  await page.route("**/api/internal/history-stats/floor", (route) => route.fulfill({ json: { years: [y(2023, "0.1200"), y(2024, "-0.3000"), y(2025, "0.4000")], missing: [] } }));
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/process");
  const box = page.getByRole("region", { name: "Mức lời khi chỉ chia tài sản rồi để yên" });
  await expect(box.getByTestId("fr-lead")).toContainText("từ cuối 2022 đến cuối 2025");
  const own = box.getByRole("table", { name: "Sổ của bạn so với để yên" });
  await expect(own.getByRole("row", { name: /2026/ })).toContainText("+2,0%");  // 30% × 1% + 10% × 2% + 10% × 5% + 50% × 2%
  await expect(own.getByRole("row", { name: /2026/ })).toContainText("+3,0 điểm");
  await expect(own.getByRole("row", { name: /2025/ })).toContainText("thiếu giá vàng");
  await box.getByLabel("Cổ phiếu (%)").fill("40");
  await expect(box.getByRole("alert")).toContainText("Tổng đang là 90%");
  await box.getByLabel("Tiền gửi (%)").fill("100");
  for (const l of ["Trái phiếu (quỹ) (%)", "Vàng (%)", "Cổ phiếu (%)"]) await box.getByLabel(l).fill("0");
  await expect(box.getByTestId("fr-lead")).toContainText("+6,0% mỗi năm");
  await box.getByRole("button", { name: "Dùng tỷ trọng Cân bằng" }).click();
  await expect(box.getByLabel("Cổ phiếu (%)")).toHaveValue("40");
  await expect(box.getByRole("table", { name: "Bốn hồ sơ mẫu của bài" }).getByText("gần nhóm rủi ro của bạn")).toHaveCount(1);
  for (const l of ["Trái phiếu (quỹ) (%)", "Cổ phiếu (%)"]) await box.getByLabel(l).fill("0");
  await box.getByLabel("Tiền gửi (%)").fill("0");
  await box.getByLabel("Vàng (%)").fill("100");
  await expect(box.getByTestId("fr-lead")).toContainText("+6,2% mỗi năm");  // 1,1³ × 0,9
  expect(await wide(page)).toBeLessThanOrEqual(0);
});
