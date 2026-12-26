import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Kịch bản phân bổ (My Portfolio buổi 2, 26/12/2026): the synthetic owner; the sums have their own tests.
test.beforeEach(async ({ context }) => signIn(context));
const wide = (page: import("@playwright/test").Page) => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);

test("the three records are kept", async ({ page }) => {
  await seedOwner(page);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/allocation");
  const outlook = page.getByRole("region", { name: "Lời kỳ vọng và lỗ tối đa của cả danh mục" });
  await outlook.getByRole("button", { name: "Điền số của bài" }).click();
  await outlook.getByLabel("Vàng: lỗ tối đa (%)").fill("");
  await outlook.getByRole("button", { name: "Lưu lời, lỗ" }).click();
  await expect(outlook.getByRole("alert")).toContainText("Vàng: nhập cả lời kỳ vọng");
  await outlook.getByLabel("Vàng: lỗ tối đa (%)").fill("7");
  await outlook.getByRole("button", { name: "Lưu lời, lỗ" }).click();
  await expect(outlook.getByRole("status")).toHaveText("Đã lưu.");
  const deploy = page.getByRole("region", { name: "Kịch bản giải ngân P × Q" });
  await deploy.getByLabel("Rẻ, tiền mạnh: dùng bao nhiêu hạn mức (%)").fill("");  // an earlier run may have kept all four
  await deploy.getByRole("button", { name: "Lưu tỷ lệ" }).click();
  await expect(deploy.getByRole("alert")).toContainText("Nhập đủ 4 ô");
  for (const [name, v] of [["Rẻ, tiền mạnh", "100"], ["Rẻ, tiền yếu", "70"], ["Đắt, tiền mạnh", "50"], ["Đắt, tiền yếu", "20"]]) await deploy.getByLabel(`${name}: dùng bao nhiêu hạn mức (%)`).fill(v);
  await deploy.getByRole("button", { name: "Lưu tỷ lệ" }).click();
  await expect(deploy.getByRole("status")).toHaveText("Đã lưu.");
  const quarter = page.getByRole("region", { name: "Xem lại tỷ trọng hàng quý" });
  await expect(quarter.getByTestId("ap-quarter")).toContainText(/Chưa xem lại|Đã xem lại/);  // a change of targets by another spec counts as a review
  await quarter.getByLabel("Giữ tỷ trọng mục tiêu, vì sao").fill("lãi suất chưa đổi hướng");
  await quarter.getByRole("button", { name: "Ghi giữ nguyên quý này" }).click();
  await expect(quarter.getByTestId("ap-quarter")).toContainText("Đã xem lại");
  await page.reload();
  await expect(quarter.getByRole("list", { name: "Các quý giữ nguyên" })).toContainText("lãi suất chưa đổi hướng");
  await expect(outlook.getByLabel("Cổ phiếu: lỗ tối đa (%)")).toHaveValue("10");
  await expect(deploy.getByLabel("Rẻ, tiền yếu: dùng bao nhiêu hạn mức (%)")).toHaveValue("70");
  expect(await wide(page)).toBeLessThanOrEqual(0);
});

test("the loss is set beside the year that was, the cell beside the budget, a change beside keeping", async ({ page }) => {
  const shares = { deposit: "0.1000", bond: "0.1500", gold: "0.1500", stocks: "0.6000", crypto: "0.0000" };
  const typed = { deposit: { gain: "4", loss: "0" }, bond: { gain: "10", loss: "5" }, gold: { gain: "15", loss: "7" }, stocks: { gain: "20", loss: "10" }, crypto: null };
  const mix = { shares, assumed: { gain: "0.1615", loss: "0.0780", missing: [], parts: [{ id: "stocks", share: "0.6000", gain: "0.1200", loss: "0.0600" }] },
    past: { from: 2014, to: 2025, covered: "1.0000", average: "0.1266", losing: 2, worst: { year: 2022, rate: "-0.1640", parts: [{ id: "stocks", points: "-0.1896" }] }, layers: { stocks: { year: 2022, rate: "-0.3159" } } },
    fall: { rate: "-0.1986", peak: "2018-03", trough: "2020-03", back: "2020-11", missing: 1 }, limit: { limit: "15", over: null }, past_limit: { limit: "15", over: "0.0486" } };
  const all = { months: 147, spells: 1, median: "0.0865", rose: "0.7211" }, now = { direction: "flat", date: "2026-11-30", value: "4.4468", change: "0.16" };
  const span = (back: number, median: string, rose: string) => ({ back, from: "2013-09-30", now, all, rows: [{ direction: "up", months: 37, spells: 9, median, rose }] });
  const bond = { date: "2026-12-25", value: "4.49", change: null, from: null };
  await page.route("**/api/internal/allocation-plan", (route) => route.fulfill({ json: { versions: { outlook: 1, deploy: 1, quarter: 0 }, phase: "up", budget_status: "ok", limit: "15", outlook: typed, held: mix, target: null, index_fall: { rate: "-0.4526", peak: "2018-04-09", trough: "2020-03-24" }, yield_rule: { supported: false, spans: [span(6, "0.0643", "0.7838"), span(3, "0.0502", "0.6757")] },
    yield_gap: { now: { date: "2026-12-25", pe: "9.91", earnings: "10.09", yield: "4.49", yield_date: "2026-12-25", gap: "5.60", middle: "4.20", wide: true }, from: "2018-02-28", gap_parts: false, pe_parts: true,
      rows: [{ id: "wide", months: 86, spells: 4, median: "0.0530", rose: "0.6500" }, { id: "dear_wide", months: 38, spells: 6, median: "-0.0320", rose: "0.3900" }] },
    deploy: { plan: { cheap_strong: 100, cheap_weak: 70, dear_strong: 50, dear_weak: 20 }, now: { cell: "cheap_weak", date: "2026-12-25", since: "2026-07-06", pe: "9.91", median: "13.65", fast: "8726547023151", slow: "12363247480637" },
      record: [{ cell: "cheap_weak", sessions: 563, spells: 6, median: "0.1370", up: "0.7780" }], from: "2018-02-13", cap: "100000000", held: "40000000", position: { percent: 70, allowed: "70000000", room: "30000000", over: null } },
    quarter: { now: "2026-Q4", reviewed: true, bond, rows: [], notes: [], changes: [{ id: "a", on: "2026-10-01", why: "vàng còn tăng", to: "2026-12-26", days: 86, moved: [{ id: "gold", by: "10", growth: "-0.0500", points: "-0.0050" }], difference: "-0.0050", reason: null }] } } }));
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/allocation");
  const held = page.getByRole("article", { name: "Tỷ trọng đang có" });
  await expect(held).toContainText("lời +16,2% một năm, lỗ tối đa 7,8%. Trong mức 15% bạn chịu được.");
  await expect(held).toContainText("năm tệ nhất −16,4% (2022)");
  await expect(held).toContainText("Phần lớn nhất của năm tệ nhất là cổ phiếu (−19,0 điểm)");
  await expect(held).toContainText("Giảm sâu nhất từ đỉnh: −19,9%. Từ đỉnh cuối tháng 03/2018 đến đáy cuối tháng 03/2020");
  await expect(held).toContainText("Vượt mức 15% bạn chịu được 4,9 điểm.");
  await expect(page.getByTestId("ap-gap")).toHaveText("Khoảng cách hiện tại: +5,60 điểm, rộng so với mức giữa 5 năm +4,20 điểm.");
  await expect(page.getByTestId("ap-gap-past")).toContainText("chưa báo trước được gì");
  await expect(page.getByRole("table", { name: "VN-Index sau khoảng cách rộng, hẹp" }).getByRole("row", { name: /P\/E đắt nhưng/ })).toContainText("−3,2%");
  await expect(page.getByTestId("ap-yield")).toContainText("chưa ủng hộ rõ quy tắc này");
  await expect(page.getByTestId("ap-yield")).toContainText("Hiện lợi suất 4,45% (30/11/2026), đi ngang trong 6 tháng (+0,16 điểm)");
  await expect(page.getByRole("table", { name: "VN-Index sau mỗi chiều lợi suất, đo 6 tháng" }).getByRole("row", { name: /Tăng/ })).toContainText("+6,4%");
  await expect(held).toContainText("Cổ phiếu: bạn đặt lỗ tối đa 10%, năm 2022 đã là −31,6%");
  await expect(page.getByTestId("ap-cell")).toHaveText("Đang ở: rẻ, tiền yếu, từ 06/07/2026.");
  await expect(page.getByRole("table", { name: "Bốn ô P × Q" }).getByRole("row", { name: /đang ở đây/ })).toContainText("78%");
  await expect(page.getByTestId("ap-position")).toContainText("ô này bạn đặt 70%");
  await expect(page.getByRole("list", { name: "Các lần đổi so với giữ nguyên" })).toContainText("kém giữ nguyên 0,5 điểm, chưa đủ một quý nên chưa kết luận");
  expect(await wide(page)).toBeLessThanOrEqual(0);
  if (process.env.SHOT) { await page.setViewportSize({ width: 1440, height: 900 }); await page.screenshot({ path: process.env.SHOT, fullPage: true }); }
});
