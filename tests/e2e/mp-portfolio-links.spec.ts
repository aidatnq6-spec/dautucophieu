import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Cấu trúc danh mục và Cổ tức so với tiền gửi (My Portfolio buổi 4): the server's own answer first, then a full one with made-up tickers.
const groups = { groups: { cyclical: "1.0000" }, none: "0.0000", unread: [], unpriced: [] };
const look = { count: 2, size: "few", effective: "1.9", short: [], pairs: [{ a: "AAA", b: "BBB", correlation: "0.82", twin: true, same_sector: false }],
  volatility: { portfolio: "0.3010", alone: "0.3204", sessions: 250, from: "2025-12-23", to: "2026-12-25" }, sectors: [{ name: "Tài nguyên cơ bản", weight: "0.6000" }], market_volatility: "0.1910", kinds: { AAA: ["cyclical"], BBB: [] },
  beta: { portfolio: "1.12", level: "market", rows: [{ symbol: "AAA", weight: "0.6000", beta: "1.30", measured: false, part: "0.78", level: "attack", volatility: "0.3500", index_correlation: "0.71" },
    { symbol: "BBB", weight: "0.4000", beta: "1.00", measured: true, part: "0.40", level: "market", volatility: "0.2800", index_correlation: "0.66" }], missing: [] }, groups };
const flat = () => document.documentElement.scrollWidth - window.innerWidth;

test("the portfolio's twins, beta and a tried change show and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/portfolio#tat-ca");
  const box = page.getByRole("region", { name: "Cấu trúc danh mục" });
  await expect(box).toContainText(/Chưa có cổ phiếu nào có giá để tính|Bạn đang nắm/);
  await page.route("**/api/internal/portfolio-links", (r) => r.fulfill({ json: { ...look, unpriced: [] } }));
  await page.route("**/api/internal/portfolio-links/risk", (r) => r.fulfill({ json: { sessions: 40, needed: 250, reason: "short" } }));
  await page.route("**/api/internal/buy-context/reached", (r) => r.fulfill({ json: { judged: 2, unjudged: [], rows: [{ symbol: "AAA", price: "60000", fair: "50000", gap: "0.2000", weight: "0.6000", beta: "1.20", dividend: "0.0310", over_deposit: "-0.0254", twins: [{ symbol: "BBB", correlation: "0.82" }] }] } }));
  await page.route("**/api/internal/portfolio-links/whatif/**", (r) => r.fulfill({ json: { before: look, after: { ...look, count: 3, pairs: [], beta: { ...look.beta, portfolio: "0.95" } }, twins: [] } }));
  await page.reload();
  await expect(box.getByTestId("pl-pairs")).toContainText("1/1 cặp đi sát nhau");
  await expect(box.getByTestId("pl-risk")).toContainText("mới có 40 phiên");
  await expect(box.getByRole("table", { name: "Vai trò của mã đã chạm định giá" })).toContainText("BBB (0,82)");
  await box.getByText("Số mã và rủi ro: đã đo").click();  // Elliott, Bài 15
  await expect(box.getByRole("table", { name: "Số mã và rủi ro" })).toContainText("24 điểm %");
  await box.getByLabel("Mua mã").fill("ccc");
  await box.getByLabel("Số tiền thử").fill("100000000");
  await box.getByRole("button", { name: "Thử", exact: true }).click();
  await expect(box.getByRole("table", { name: "Trước và sau khi thử" }).getByRole("row", { name: /Beta danh mục/ })).toContainText("0,95");
  expect(await page.evaluate(flat)).toBeLessThanOrEqual(0);
  if (process.env.SHOT) await box.screenshot({ path: process.env.SHOT });
});

test("cash dividends stand beside a deposit and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/watchlist");
  const box = page.getByRole("region", { name: "Cổ tức so với tiền gửi" });
  await expect(box.getByTestId("dd-lead")).toBeVisible();
  await page.route("**/api/internal/dividend-deposit", (r) => r.fulfill({ json: { since: 2022, tax: "0.05", deposit: { rate: "0.0564", date: "2026-12-26" }, unread: ["CCC"],
    rows: [{ symbol: "AAA", reason: null, cash: "3000", yield: "0.1100", net: "0.1045", over: "0.0481", years: 4, of: 4, held: true }] } }));
  await page.reload();
  await expect(box.getByTestId("dd-lead")).toContainText("1/1 mã trả cổ tức tiền mặt sau thuế cao hơn lãi gửi 12 tháng (5,6%)");
  await expect(box.getByRole("row", { name: /AAA/ })).toContainText("+4,8 điểm");
  expect(await page.evaluate(flat)).toBeLessThanOrEqual(0);
});
