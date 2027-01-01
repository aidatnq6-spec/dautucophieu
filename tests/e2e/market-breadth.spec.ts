import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Độ rộng thị trường (DHE Bài 01, spec 2026-12-27): the fixture stores no long prices, then a full answer as the server would give it.
test("a rise most tickers do not share is said, with its past record, and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/market");
  const box = page.getByRole("region", { name: "Độ rộng thị trường" });
  await expect(box).toContainText(/Kho giá chưa có mã nào|Chưa đủ lịch sử|mã đóng cửa trên trung bình/);
  const g = (median: number | null, tickers = 22) => ({ tickers, median });
  const groups = { banks: g(0.021), vn30: g(0.034, 30), rest: g(-0.018, 370) };
  await page.route("**/api/internal/market/breadth", (route) => route.fulfill({ json: { reason: null, end: "2026-12-25", tickers: 412, not_read: 0, vn30_as_of: "2026-12-23",
    above_ma50: { above: 140, counted: 410 }, moves: [{ sessions: 20, index: 0.0427, up: 150, down: 240, groups }, { sessions: 60, index: 0.05, up: 160, down: 235, groups }],
    line: [{ date: "2026-12-24", index: 1560, ad: 0 }, { date: "2026-12-25", index: 1573.14, ad: -90 }], state: "weak_rise",
    falls: { now: { date: "2026-12-25", index: -0.1805, tickers: 407, median: -0.3033, from30: 0.5061, from50: 0.1843, from70: 0.0172 }, waiting: 305,
      lows: [{ date: "2026-12-24", index: -0.1924, tickers: 407, median: -0.3087, from30: 0.5184, from50: 0.1941, from70: 0.0197, over: false }, { date: "2022-11-15", index: -0.4034, tickers: 385, median: -0.5729, from30: 0.826, from50: 0.6052, from70: 0.3065, over: true }],
      floor: { last: { date: "2026-12-25", floor: 26, counted: 412 }, most: { date: "2026-12-24", floor: 34, counted: 412 }, years: [{ year: "2026", sessions: 3 }, { year: "2022", sessions: 45 }] } },
    lopsided: { last: { date: "2026-12-25", up: 60, down: 300, way: "down", low: false, index: -0.021 }, recent: [{ date: "2026-12-25", up: 60, down: 300, way: "down", low: false, index: -0.021 }], since: "2014-01-06",
      groups: { up_low: { counted: 20, up: 17, median: 0.095, median_worst: -0.021 }, low: { counted: 29, up: 18, median: 0.033, median_worst: -0.05 }, up: { counted: 52, up: 36, median: 0.039, median_worst: -0.03 },
        down: { counted: 64, up: 44, median: 0.042, median_worst: -0.03 }, usual: { counted: 160, up: 100, median: 0.027, median_worst: -0.04 } } },
    vn100_as_of: "2026-11-16", orders: { down: 76, up: 5, counted: 100, share: 0.76, since: "2016-01-04", median: 0.23, higher: 0.03, high: 0.75, marks: ["2026-07-21", "2026-12-24"],
      past: { counted: 11, up: 7, median: 0.064, median_worst: -0.05 }, usual: { counted: 130, up: 85, median: 0.028, median_worst: -0.04 }, line: [{ date: "2026-12-24", share: 0.75 }, { date: "2026-12-25", share: 0.76 }] },
    history: { from: "2013-03-19", episodes: [{ date: "2026-09-04", rise: 0.0427, up: 190, down: 205, after: -0.1082, worst: -0.1206 }, { date: "2026-12-25", rise: 0.0427, up: 150, down: 240, after: null, worst: null }],
      weak: { counted: 20, up: 9, median: -0.019, median_worst: -0.0494 }, usual: { counted: 169, up: 108, median: 0.0286, median_worst: -0.0391 } } } }));
  await page.reload();
  await expect(box.getByTestId("mb-lead")).toContainText("nhưng đa số mã giảm: 150 mã tăng, 240 mã giảm");
  await expect(box.getByRole("img", { name: /Đường tăng trừ giảm/ })).toBeVisible();
  const falls = box.getByRole("group", { name: "Mức rơi của cả sàn" });
  await expect(falls).toContainText("51% số mã đã giảm từ 30%, 18% đã giảm từ 50%");
  const lows = falls.getByRole("table", { name: "Hôm nay cạnh các đáy trước" }).getByRole("row");
  await expect(lows.filter({ hasText: "24/12/2026" })).toContainText("thấp nhất đến nay");
  await expect(lows.filter({ hasText: "15/11/2022" })).toContainText("−57,3%");
  await expect(falls).toContainText("26/412 mã giảm sát sàn");
  await falls.getByText("Số phiên như vậy từng năm trước").click();
  await expect(falls).toContainText("2022: 45 phiên");
  const oneWay = box.getByRole("group", { name: "Phiên một chiều" });
  await expect(oneWay).toContainText("60 mã tăng, 300 mã giảm, số mã giảm gấp 5,0 lần");
  await oneWay.getByText("60 phiên sau những phiên như vậy").click();
  await expect(oneWay).toContainText("tăng 17/20 lần");
  const orders = box.getByRole("group", { name: "VN100 xếp lớp" });
  await expect(orders).toContainText("76/100 mã VN100 đang xếp lớp giảm, 5 mã xếp lớp tăng");
  await expect(orders.getByRole("img", { name: /Tỷ lệ mã xếp lớp giảm/ })).toBeVisible();
  await orders.getByText("Những lần tỷ lệ lên từ 75%").click();
  await expect(orders).toContainText("tăng 7/11 lần");
  await expect(orders).toContainText("24/12/2026, 21/07/2026");
  await box.getByText("Những lần VN-Index tăng từ 3%").click();
  await expect(box).toContainText("tăng 9/20 lần");
  await expect(box.getByRole("table", { name: "Các lần tăng mà đa số mã giảm" })).toContainText("−10,8%");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
