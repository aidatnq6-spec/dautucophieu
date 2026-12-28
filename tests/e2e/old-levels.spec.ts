import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Phá đỉnh, thủng đáy (DHE Bài 04, spec 2026-12-27).
test("tickers past an old high or low are listed, the wick alone apart, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 1280, height: 900 });
  const h = { n: 1703, windows: 129, median: 0.0078, usual: -0.0045, won: 0.53, usual_won: 0.47, gap: 0.0135, verdict: "yes" };
  const row = { kind: "high", how: "close", on: "2026-12-18", ago: 5, level: 120, level_on: "2026-09-06", volume_ratio: 2.5, rsi: 72, close: 123, away: 0.025, holds: true,
    range: { base: 105, base_lost: false, marks: [{ times: 0.5, price: 127.5, reached: "2026-12-21" }, { times: 1, price: 135, reached: null }] } };
  await page.route("**/api/internal/trend/breaks", (route) => route.fulfill({ json: { date: "2026-12-25", recent: 20, checked: 59, missing: [], held: ["FPT"],
    rows: [{ symbol: "FPT", ...row }, { symbol: "HPG", ...row, how: "wick", close: 118, away: -0.0167, holds: false, volume_ratio: null, rsi: null, range: null },
      { symbol: "VCB", ...row, on: "2026-12-15", ago: 8, volume_ratio: 1, rsi: 60 },
      { symbol: "MBB", ...row, kind: "low", level: 20, close: 19.5, away: -0.025, range: null, double: ["2026-08-03", "2026-09-06"] }],
    records: { high_closed: { id: "high_closed", lesson: "Bài 04", scope: "stocks", expect: "better", text: "x", h: { "20": h, "60": h }, verdict: "yes" }, high_wick: null, low_closed: null } } }));
  await page.goto("/trend");
  const box = page.getByRole("region", { name: "Phá đỉnh, thủng đáy" });
  const older = box.getByText("1 lần cũ hơn 5 phiên"), wick = box.getByText("Chỉ râu nến vượt đỉnh cũ (1)");
  await expect(box.getByRole("table", { name: "Đóng cửa vượt đỉnh cũ", exact: true })).not.toContainText("VCB");
  await expect(box.getByRole("table")).toHaveCount(2);  // the older ones and the wicks are folded
  await older.click();
  await expect(box.getByRole("table", { name: "Đóng cửa vượt đỉnh cũ, cũ hơn 5 phiên" })).toContainText("VCB");
  await older.click();
  await wick.click();
  await expect(box.getByRole("table", { name: "Đóng cửa vượt đỉnh cũ" })).toContainText("khối lượng lớn");
  await expect(box).toContainText("1 trong 2 lần ở bảng có khối lượng lớn");
  await expect(box.getByRole("table", { name: "Đóng cửa vượt đỉnh cũ" })).toContainText("Mốc biên độ 0,5 lần: 127,50 (đã tới 21/12/2026) · 1 lần: 135,00");
  await expect(box.getByRole("table", { name: "Đóng cửa vượt đỉnh cũ" })).toContainText("RSI từ 70");
  await expect(box.getByRole("table", { name: "Chỉ râu nến vượt đỉnh cũ" })).not.toContainText("RSI từ 70");
  await expect(box).toContainText("1 trong 2 lần ở bảng có RSI từ 70");
  await expect(box).toContainText("Mua ở một phiên bất kỳ, giá đi được quãng tương tự 69% và 53%");
  await expect(box).toContainText("Đã đo: 20 phiên sau khi cổ phiếu đóng cửa vượt đỉnh cũ");
  await expect(box.getByRole("table", { name: "Chỉ râu nến vượt đỉnh cũ" })).toContainText("HPG");
  await expect(box).toContainText("Đã đo: tốt hơn thường sau 20 phiên; nhóm RSI từ 70 không kém hơn");
  await expect(box.getByRole("table", { name: "Đóng cửa dưới đáy cũ" })).toContainText("đáy đôi03/08/2026 và 06/09/2026; đã đo: chờ hồi 5% kém bán ngay 2,1%");
  await expect(box).toContainText("1 trong 1 lần ở bảng là đáy đôi");
  await expect(box).toContainText("chờ hồi rồi bán không hơn bán ngay");
  const notes = box.getByTestId("notes");
  await expect(notes.locator("p").first()).toBeHidden();  // closed at first (spec 2026-12-28-gom-chu-bieu-do-design.md)
  await notes.locator("summary").click();
  await expect(notes.locator("p").first()).toBeVisible();
  await box.getByRole("button", { name: "Đang nắm" }).click();
  await expect(box.getByRole("table")).toHaveCount(1);
  // Narrow screen: one line per ticker, the rest on a tap (spec 2026-12-28-mot-dong-moi-ma-design.md).
  await page.setViewportSize({ width: 375, height: 900 });
  await expect(box.getByRole("table")).toHaveCount(0);
  const fpt = box.getByRole("list", { name: "Đóng cửa vượt đỉnh cũ" }).getByRole("listitem").filter({ hasText: "FPT" });
  await expect(fpt.locator("summary")).toHaveText("18/12 · cao hơn mức cũ 2,5% khối lượng lớn RSI từ 70");
  await expect(fpt.getByText("gấp 2,5 lần")).toBeHidden();
  await fpt.locator("summary").click();
  await expect(fpt.getByText("gấp 2,5 lần")).toBeVisible();
  await expect(fpt).toContainText("Mốc biên độ 0,5 lần: 127,50");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
