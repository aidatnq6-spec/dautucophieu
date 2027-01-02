import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Synthetic fixture snapshot only.
test.beforeEach(async ({ context }) => signIn(context));

async function openTrend(page: import("@playwright/test").Page) {
  await page.goto("/trend#tat-ca");
  await expect(page.getByText("Đang tải…")).toHaveCount(0);
}

test("the board shows MACD and RSI by frame and highlights what changed", async ({ page }) => {
  await openTrend(page);
  const fpt = page.getByRole("table", { name: "FPT" });
  await expect(fpt.getByRole("row", { name: /MACD/ })).toContainText("up,>0");
  await expect(fpt.getByRole("row", { name: /RSI/ })).toContainText("63");
  await expect(page.getByRole("region", { name: "FPT" })).toContainText("D1 MACD trước: down,<0");
  await expect(page.getByRole("region", { name: "FPT" })).toContainText("D1 RSI trước: trung tính");
  // Reasons for empty cells sit once under the card, naming their frames, not inside the narrow cells.
  await expect(page.getByRole("region", { name: "FPT" })).toContainText("H1: Chưa có giá của phiên");
  await expect(page.getByRole("region", { name: "VN10Y" })).toContainText("M, W, D1, H4, H1: Không có nguồn miễn phí hợp lệ");
  await expect(page.getByText(/so với phiên 22\/10\/2026/)).toBeVisible();
  await expect(page.getByText(/không phải khuyến nghị/)).toBeVisible();
});

test("the price board lists the indices and watched tickers in exchange colours and opens a candle chart with MACD and RSI", async ({ page }) => {
  await openTrend(page);
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  const list = box.getByRole("table", { name: "Bảng giá" });
  await expect(list.getByRole("row", { name: /VNINDEX/ })).toContainText("1.741,62−13,99−0,80%");
  await expect(list.getByRole("row", { name: /FPT/ })).toContainText("56,30+3,60+6,83%");
  await expect(list.getByRole("row", { name: /FPT/ }).locator("td").first()).toHaveClass(/tb-ceil/);  // at the ceiling: purple
  await expect(box.getByTestId("tb-status")).toContainText("Chưa có giá: VN30");
  await expect(box.getByRole("group", { name: "Biểu đồ VNINDEX" }).getByTestId("tb-chart-caption")).toContainText("Nến ngày · 60 nến · điểm");
  await list.getByRole("row", { name: /FPT/ }).click();
  const fpt = box.getByRole("group", { name: "Biểu đồ FPT" });
  await expect(fpt.getByTestId("tb-chart-caption")).toContainText("nghìn đồng");
  await expect(fpt.getByTestId("tb-canvas").locator("canvas").first()).toBeVisible();
  await expect(fpt.getByTestId("tb-canvas")).toHaveAttribute("data-live-close", "56.3");  // today's candle follows the board
  await fpt.getByRole("radio", { name: "Tuần" }).click();
  await expect(fpt.getByTestId("tb-chart-caption")).toContainText("Nến tuần");
  await expect(fpt.getByTestId("chart-notes")).toContainText("gộp từ nến ngày");
  await fpt.getByRole("radio", { name: "Tháng" }).click();
  await expect(fpt.getByTestId("tb-chart-caption")).toContainText("Nến tháng");
  await expect(fpt.getByTestId("tb-canvas").locator("canvas").first()).toBeVisible();
  await fpt.getByRole("radio", { name: "1 giờ" }).click();
  await expect(fpt.getByTestId("tb-chart-caption")).toContainText("Nến 1 giờ");
  await expect(box).toContainText("trần 56,30");
  // Vĩ mô rows: closes with their date, Bitcoin live against 24 hours before, missing series without a number.
  await expect(list.getByRole("row", { name: /Bitcoin/ })).toContainText("so với 24 giờ trước77.220,00−780,00−1,00%");
  await expect(list.getByRole("row", { name: /DXY/ })).toContainText("đóng cửa 29/09");
  await expect(list.getByRole("row", { name: /Dầu WTI/ })).toContainText("Dầu WTI———");
  await list.getByRole("row", { name: /DXY/ }).click();
  const dxy = box.getByRole("group", { name: "Biểu đồ DXY" });
  await expect(dxy).toContainText("Nguồn chỉ có giá ngày");  // still on the hourly frame
  await dxy.getByRole("radio", { name: "Ngày" }).click();
  await expect(dxy.getByTestId("tb-chart-caption")).toContainText("Giá đóng cửa theo ngày · 60 điểm · điểm");
});

test("a price level is set for the ticker picked, listed as waiting, and removed", async ({ page }) => {
  await openTrend(page);
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const alerts = box.getByRole("region", { name: "Cảnh báo giá" });
  await alerts.getByLabel("Điều kiện").selectOption("below");
  await alerts.getByLabel("Mức giá FPT").fill("50,5");
  await expect(alerts.getByTestId("alert-preview")).toHaveText("Mức: 50,50");
  await alerts.getByRole("button", { name: "Thêm" }).click();
  const list = alerts.getByRole("list", { name: "Danh sách cảnh báo" });
  await expect(list).toContainText("FPT ≤ 50,50");
  await expect(list).toContainText("đang chờ");
  await list.getByRole("button", { name: "Xóa cảnh báo FPT ≤ 50.5" }).click();
  await expect(alerts.getByRole("list", { name: "Danh sách cảnh báo" })).toHaveCount(0);
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /Bitcoin/ }).click();
  await expect(alerts).toContainText("chưa có cho các biến vĩ mô");
});

test("a level and a trend line are drawn on the price pane, kept per frame, and cleared", async ({ page }) => {
  await openTrend(page);
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const fpt = box.getByRole("group", { name: "Biểu đồ FPT" });
  const canvas = fpt.getByTestId("tb-canvas");
  await expect(canvas.locator("canvas").first()).toBeVisible();
  await expect(canvas).toHaveAttribute("data-ready", /.+/);  // the chart takes drawing presses
  const tools = fpt.getByRole("toolbar", { name: "Công cụ vẽ" });
  const size = (await canvas.boundingBox())!;
  await tools.getByRole("button", { name: "Đường ngang" }).click();
  await canvas.click({ position: { x: size.width * 0.5, y: 120 } });
  const list = fpt.getByRole("list", { name: "Hình vẽ" });
  await expect(list).toContainText("Đường ngang");
  await expect(canvas).toHaveAttribute("data-drawings", "1");
  await fpt.getByRole("radio", { name: "1 giờ" }).click();
  await expect(fpt.getByTestId("tb-chart-caption")).toContainText("Nến 1 giờ");
  await expect(fpt.getByTestId("tb-chart-caption")).toContainText(/Nguồn chỉ giữ khoảng 6 tháng nến giờ, ở đây từ \d\d\/\d\d\/\d{4}/);
  await expect(canvas).toHaveAttribute("data-ready", "1H");  // the hourly chart is built and takes presses
  await expect(list).toContainText("Đường ngang");  // a level shows on both frames
  await expect(tools.getByRole("button", { name: "Con trỏ" })).toHaveAttribute("aria-pressed", "true");  // back to the pointer once drawn
  await tools.getByRole("button", { name: "Đường xu hướng" }).click();
  // Press on one candle, drag to another, let go: measured again, the hourly chart may sit elsewhere on the page.
  const hourly = (await canvas.boundingBox())!;
  await page.mouse.move(hourly.x + hourly.width * 0.4, hourly.y + 150);
  await page.mouse.down();
  await page.mouse.move(hourly.x + hourly.width * 0.55, hourly.y + 125, { steps: 5 });
  await page.mouse.move(hourly.x + hourly.width * 0.7, hourly.y + 100, { steps: 5 });
  await page.mouse.up();
  await expect(list).toContainText("Đường xu hướng");
  await expect(canvas).toHaveAttribute("data-drawings", "2");
  // A press let go on the same candle draws nothing.
  await tools.getByRole("button", { name: "Đường xu hướng" }).click();
  await canvas.click({ position: { x: size.width * 0.3, y: 140 } });
  await expect(canvas).toHaveAttribute("data-drawings", "2");
  await page.keyboard.press("Escape");
  await fpt.getByRole("radio", { name: "Ngày" }).click();
  await expect(fpt.getByTestId("tb-chart-caption")).toContainText("Nến ngày");
  await expect(list).not.toContainText("Đường xu hướng");  // the hourly trend line stays on the hourly frame
  page.once("dialog", (d) => void d.accept());
  await tools.getByRole("button", { name: "Xóa hết" }).click();
  await expect(fpt.getByRole("list", { name: "Hình vẽ" })).toHaveCount(0);
});

test("the MACD and RSI panes keep a readable height under the candles", async ({ page }) => {
  await openTrend(page);
  const canvas = page.getByRole("region", { name: "Bảng giá và biểu đồ" }).getByTestId("tb-canvas");
  await expect(canvas.locator("canvas").first()).toBeVisible();
  // One table row per pane, with a thin separator row between them.
  const panes = async () => (await canvas.locator("table > tr, table > tbody > tr").evaluateAll((rows) => rows.map((r) => r.getBoundingClientRect().height)))
    .filter((h) => h > 5);
  await expect.poll(async () => (await panes()).length).toBe(4);  // price, MACD, RSI, time axis
  const [price, macd, rsi] = await panes();
  expect(price).toBeGreaterThan(250);
  expect(macd).toBeGreaterThan(80);
  expect(rsi).toBeGreaterThan(70);
});

for (const width of [375, 1440]) {
  test(`the trend page has no horizontal scroll, on the page or inside any card, at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await openTrend(page);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(0);
    const wider = await page.evaluate(() => [...document.querySelectorAll(".trend-card")]
      .filter((card) => [...card.querySelectorAll("*")].some((el) => el.scrollWidth > el.clientWidth + 1 && ["auto", "scroll"].includes(getComputedStyle(el).overflowX)))
      .map((card) => card.getAttribute("aria-label")));
    expect(wider).toEqual([]);
    const tooWide = await page.evaluate(() => [...document.querySelectorAll(".trend-card table")]
      .filter((t) => t.getBoundingClientRect().width > (t.closest(".trend-card") as HTMLElement).getBoundingClientRect().width + 1).length);
    expect(tooWide).toBe(0);
  });
}

test("MACD base zones and the rising channels through them, on weekly, daily and hourly bars, with the owner's lookback and no forecast", async ({ page }) => {
  await openTrend(page);
  const box = page.getByRole("region", { name: "Đáy nhịp và kênh tăng" });
  await expect(box.getByLabel("Mã", { exact: true })).toHaveValue("VNINDEX");
  await expect(box).toContainText("Chưa có kênh");  // the fixture's VN-Index has a few weeks only
  await box.getByLabel("Mã", { exact: true }).selectOption("MWG");
  const chans = box.getByRole("table", { name: /Các kênh/ });
  await expect(chans).toContainText("Kênh final");
  await expect(box.getByRole("table", { name: /Vùng đáy MACD nến tuần trong 5 năm/ })).toContainText("điểm 0");
  await expect(box).toContainText(/Nến tuần \d{2}\/\d{2}\/\d{4} đóng cửa/);
  const rules = box.getByTestId("notes").getByText(/Thang thường, nến tuần/);
  await expect(rules).toBeHidden();  // closed at first (spec 2026-12-28-gom-chu-bieu-do-design.md)
  await box.getByTestId("notes").locator("summary").click();
  await expect(rules).toBeVisible();
  await expect(rules).toContainText("không kéo kênh ra");
  await expect(box.getByTestId("channels-caption")).toBeVisible();
  await box.getByRole("button", { name: "3 năm" }).click();
  await expect(box.getByRole("table", { name: /Vùng đáy MACD nến tuần trong 3 năm/ })).toBeVisible();
  await box.getByRole("radio", { name: "Ngày" }).click();
  await expect(box.getByRole("button", { name: "12 tháng" })).toHaveAttribute("aria-pressed", "true");
  await expect(box).toContainText(/nến ngày/);
  await box.getByRole("radio", { name: "1 giờ" }).click();
  await expect(box.getByRole("button", { name: "4 tuần" })).toHaveAttribute("aria-pressed", "true");
});

test("once a channel is left, the Key Level tells the lesson's two cases with what was measured, and takes an alert", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  const key = { date: "2026-11-02", price: "24.5" };
  await page.route("**/api/internal/trend/channels/VNINDEX/**", async (route) => { await new Promise((done) => setTimeout(done, 1500)); await route.continue(); });  // the first ticker answers last
  await page.route("**/api/internal/trend/channels/FPT/1W/*", (route) => route.fulfill({ json: { symbol: "FPT", label: "FPT", unit: "nghìn đồng", basis: "ohlc", note: null, frame: "W", n: 5, reason: null,
    bars: 200, last_bar: "2026-12-14", in_progress: null, zero: null, points: {}, bases: [], channels: [],
    status: { state: "below", since: "2026-12-07", close: "25.1", lower: "26.00", upper: "35.00", key: { ...key, under: false } },
    breaks: [{ date: "2026-12-07", close: "25.5", lower: "25.90", from: key, to: key, key, fate: "open", fate_on: null },
      { date: "2026-06-01", close: "20", lower: "21.00", from: key, to: key, key, fate: "new_high", fate_on: "2026-07-06" }] } }));
  await openTrend(page);
  const box = page.getByRole("region", { name: "Đáy nhịp và kênh tăng" });
  await box.getByLabel("Mã", { exact: true }).selectOption("FPT");
  const level = box.getByRole("group", { name: "Key Level" });
  await expect(level).toContainText("đã ra khỏi kênh nhưng đóng cửa 25,10 còn trên mức này");
  await expect(level).toContainText("Đã đo: mua khi còn trên hay sau khi thủng mức này đều không khác thường rõ");
  await expect(level).not.toContainText("35% lên đỉnh mới trước");
  await expect(box.getByTestId("notes")).toContainText("35% lên đỉnh mới trước, 57% đóng cửa dưới Key Level trước");
  await box.getByText("Các lần phá kênh final (2)").click();
  await expect(box).toContainText("còn trên Key Level 24,50, chưa lên đỉnh mới");
  await expect(box).toContainText("lên đỉnh mới (06/07/2026)");
  await level.getByRole("button", { name: "Đặt cảnh báo FPT dưới Key Level 24,50" }).click();
  await expect(level.getByRole("status")).toContainText("Đã đặt cảnh báo FPT ≤ 24,50");
  const alerts = page.getByRole("region", { name: "Cảnh báo giá" });
  await expect(alerts.getByRole("list", { name: "Danh sách cảnh báo" })).toContainText("FPT ≤ 24,50");  // the list above reads itself again
  await alerts.getByRole("button", { name: /Xóa cảnh báo FPT ≤ 24/ }).click();
  await expect(alerts).not.toContainText("FPT ≤ 24,50");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("no horizontal scroll with the channel tables at 375px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await openTrend(page);
  const box = page.getByRole("region", { name: "Đáy nhịp và kênh tăng" });
  await box.getByLabel("Mã", { exact: true }).selectOption("MWG");
  await expect(box.getByRole("table", { name: /Các kênh/ })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("on the weekly and daily charts, Kênh draws the base zones and channels as a read-only layer, off by default", async ({ page }) => {
  await openTrend(page);
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /US10Y/ }).click();
  const chart = box.getByRole("group", { name: "Biểu đồ US10Y" });
  await chart.getByRole("radio", { name: "Tháng" }).click();
  await expect(chart.getByRole("group", { name: "Kênh" })).toHaveCount(0);  // not on monthly bars
  await chart.getByRole("radio", { name: "Tuần" }).click();
  const canvas = chart.getByTestId("tb-canvas");
  await expect(chart.getByRole("button", { name: "Tắt" })).toHaveAttribute("aria-pressed", "true");
  await expect(canvas).toHaveAttribute("data-overlay", "0");
  await chart.getByRole("button", { name: "5 năm" }).click();
  await expect(chart.getByTestId("tb-channel-caption")).toContainText("vùng đáy MACD");
  await expect(canvas).not.toHaveAttribute("data-overlay", "0");
  await expect(chart.getByRole("list", { name: "Hình vẽ" })).toHaveCount(0);  // not mixed with the owner's drawings
  await chart.getByRole("button", { name: "Tắt" }).click();
  await expect(canvas).toHaveAttribute("data-overlay", "0");
  await chart.getByRole("radio", { name: "Ngày" }).click();
  await expect(chart.getByRole("button", { name: "Tắt" })).toHaveAttribute("aria-pressed", "true");  // each frame has its own switch
  await chart.getByRole("button", { name: "12 tháng" }).click();
  await expect(chart.getByTestId("tb-channel-caption")).toContainText("vùng đáy MACD");
  await expect(canvas).not.toHaveAttribute("data-overlay", "0");
  await chart.getByRole("radio", { name: "1 giờ" }).click();
  await expect(chart).toContainText("Nguồn chỉ có giá ngày");  // no hourly closes for US10Y, so no chart and no channel switch
  await expect(chart.getByRole("group", { name: "Kênh" })).toHaveCount(0);
});

test("Lọc theo mã đang nắm narrows the price list's stocks and the Cổ phiếu cards; indices and Vĩ mô stay", async ({ page }) => {
  await seedOwner(page);
  await openTrend(page);
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  const list = box.getByRole("table", { name: "Bảng giá" });
  await expect(list.getByRole("row", { name: /FPT/ })).toBeVisible();
  const boardHeld = box.getByRole("group", { name: "Lọc theo mã đang nắm" });
  await boardHeld.getByRole("button", { name: "Chưa nắm" }).click();
  await expect(list.getByRole("row", { name: /FPT/ })).toHaveCount(0);
  await expect(list.getByRole("row", { name: /VNINDEX/ })).toBeVisible();
  await boardHeld.getByRole("button", { name: "Đang nắm" }).click();
  await expect(list.getByRole("row", { name: /FPT/ })).toBeVisible();

  const stocks = page.getByRole("region", { name: "Cổ phiếu", exact: true });
  const cardsHeld = stocks.getByRole("group", { name: "Lọc theo mã đang nắm" });
  await cardsHeld.getByRole("button", { name: "Chưa nắm" }).click();
  await expect(stocks.getByRole("table", { name: "FPT" })).toHaveCount(0);
  await expect(stocks).toContainText("Không có mã nào khớp bộ lọc.");
  await cardsHeld.getByRole("button", { name: "Đang nắm" }).click();
  await expect(stocks.getByRole("table", { name: "FPT" })).toBeVisible();
  await expect(page.getByRole("region", { name: "VN10Y" })).toBeVisible();

  const channels = page.getByRole("region", { name: "Đáy nhịp và kênh tăng" });
  await expect(channels.getByRole("group", { name: "Lọc theo mã đang nắm" }).getByRole("button", { name: "Đang nắm" })).toBeEnabled();
});

test("the candles turn black and white, stay so after a reload, and turn back (DHE Bài 01, 27/12/2026)", async ({ page }) => {
  await openTrend(page);
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  const canvas = box.getByTestId("tb-canvas"), look = box.getByRole("group", { name: "Màu nến" });
  await expect(canvas).toHaveAttribute("data-look", "colour");
  await look.getByRole("button", { name: "Trắng đen" }).click();
  await expect(canvas).toHaveAttribute("data-look", "mono");
  await expect(look).toContainText("Thân trắng là nến tăng, thân đen là nến giảm");
  await page.reload();
  await expect(canvas).toHaveAttribute("data-look", "mono");
  await look.getByRole("button", { name: "Xanh đỏ" }).click();
  await expect(canvas).toHaveAttribute("data-look", "colour");
});

test("the lesson's MACD case is named by day and week beside what was measured (DHE Bài 04, 27/12/2026)", async ({ page }) => {
  const h = { n: 2364, windows: 129, median: -0.0056, usual: -0.0045, won: 0.44, usual_won: 0.46, gap: -0.005, verdict: "none", rose: 0.5034, usual_rose: 0.5199 };
  const now = { case: "neg_down", since: "2026-10-01", bar: "2026-10-23", line: -1, signal: -0.5 };
  await page.route("**/api/internal/trend/macd/*", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-1), reason: null, day: now, week: { ...now, case: "pos_up" }, ambush: null, gold: { on: "2026-10-21" }, index: false, month_rising: true,
    spell: { from: "2026-03-01", open: true, weeks: 2 }, record: { id: "macd_neg_down", lesson: "Bài 04", scope: "stocks", expect: "worse", text: "x", h: { "20": h, "60": h }, verdict: "none" },
    tired: { since: "2026-10-20", record: { id: "ell_macd_tired", lesson: "Elliott, Bài 12", scope: "stocks", expect: "worse", text: "x", h: { "20": { ...h, verdict: "yes" }, "60": { ...h, gap: -0.012, verdict: "yes" } }, verdict: "yes" } } } }));
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const state = box.getByRole("group", { name: "Trạng thái MACD" });
  await expect(state).toContainText("Xu hướng tăng đang suy yếu từ 20/10/2026");
  await expect(state).toContainText("Lúc xem lại, không phải lệnh bán");
  await expect(state).toContainText("Điểm mua vàng theo bài ngày 21/10/2026");  // Elliott, Bài 15
  await expect(state).toContainText("Không phải lý do để mua");
  await expect(state).toContainText("Ngày: giảm rất mạnh · Tuần: tăng rất mạnh");
  await state.locator("summary").click();
  await expect(state).toContainText("đến nay đã có 2 nhịp tăng tuần");
  await expect(state).toContainText("nên không cần chờ nhịp chỉnh đó");
  await expect(state).toContainText("Đã đo: không khác thường rõ sau 20 phiên");
  await expect(box.getByTestId("chart-notes")).toContainText("Giá cao hơn 50% số lần, bình thường 52%");
  await expect(box.getByTestId("chart-notes")).toContainText("Sau 60 phiên chênh −1,2 điểm % so với ngày thường (2.364 lần)");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("radio", { name: "Tháng" }).click();
  await expect(state).toHaveCount(0);
});

const rsiFrame = { rsi: 38.2, zone: "down", bar: "2026-10-23", levels: [{ level: 20, price: null, away: null }, { level: 40, price: 53.6, away: 0.0094 }, { level: 60, price: 61.2, away: 0.1525 }, { level: 80, price: 74, away: 0.3936 }] };
const strength = { day: { rsi: 38.2, fast: 41.5, base: 48.3, side: "down", layers: "down", bar: "2026-10-23" }, week: { rsi: 47, fast: 45.1, base: 51.2, side: null, layers: "down", bar: "2026-10-12" } };
const rsiStory = { index: false, reason: null, bar: "2026-10-23", close: 53.1, trend: "down", hours: null, strength, frames: { day: rsiFrame, week: { ...rsiFrame, rsi: 47, zone: "both" }, month: null } };

test("the chart tells the lesson's RSI zone by frame and the closes that bring RSI to its levels (DHE cao cấp, Bài 01, 28/12/2026)", async ({ page }) => {
  await page.route("**/api/internal/trend/rsi/*", (route) => route.fulfill({ json: { ...rsiStory, symbol: route.request().url().split("/").at(-1) } }));
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const card = box.getByRole("group", { name: "RSI theo bài" });
  await expect(box.getByTestId("tb-canvas")).toHaveAttribute("data-rsi-levels", "60,20");
  await expect(box.getByTestId("chart-notes")).toContainText("mốc 60 và 20 của bài vì MA50 dưới MA200");
  await expect(card.locator("summary")).toContainText("Ngày: 38,2 · Tuần: 47,0 · Tháng: chưa đủ nến");
  await card.locator("summary").click();
  await expect(card.getByRole("table", { name: "Giá đóng cửa đưa RSI về từng mốc" }).getByRole("row", { name: /^40/ })).toContainText("53,60");
  await expect(box.getByTestId("chart-notes")).toContainText("Mốc 40 không đặc biệt");
  await expect(card).toContainText("Cường độ khung ngày: RSI 38,2, MA9 41,5, EMA45 48,3; đồng thuận giảm");  // Elliott, Bài 22
  await expect(card).toContainText("Cường độ khung tuần: RSI 47,0, MA9 45,1, EMA45 51,2; giá xếp lớp giảm, RSI chưa xếp lớp");
  await expect(box.getByTestId("tb-canvas")).toHaveAttribute("data-rsi-averages", "2");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("radio", { name: "Tháng" }).click();
  await expect(card).toBeVisible();
  await expect(box.getByTestId("tb-canvas")).toHaveAttribute("data-rsi-levels", "70,30");  // measured by day and week only
  await box.getByRole("radio", { name: "1 giờ" }).click();
  await expect(card).toHaveCount(0);
});

test("a divergence is drawn on the price and on the RSI with its Confirm level, where an alert can be set (DHE cao cấp, Bài 01, 28/12/2026)", async ({ page }) => {
  await openTrend(page);
  const { bars } = await page.evaluate(() => fetch("/api/internal/trend/chart/FPT/1D").then((r) => r.json())) as { bars: { t: string }[] };
  const [a, low, z, known, last] = [-30, -20, -10, -5, -1].map((i) => bars.at(i)!.t);
  const pairOf = (v: number[]) => ({ high: { kind: "high", known, passed: null, passed_t: null, confirm: { t: low, on: low, price: "48.20" }, points: [{ t: a, on: a, price: 60, value_t: a, value: v[0] }, { t: z, on: z, price: 62, value_t: z, value: v[1] }] }, low: null });
  await page.route("**/api/internal/trend/divergence/*/1D", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-2), interval: "1D", index: false, reason: null, bar: last, last, macd: pairOf([1.2, 0.8]), rsi: pairOf([74.1, 66]) } }));
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), canvas = box.getByTestId("tb-canvas");
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const pair = box.getByRole("group", { name: "Phân kỳ ngày" }), draw = box.getByRole("group", { name: "Vẽ trên biểu đồ" });
  await expect(pair.locator("summary")).toHaveText("MACD và RSI, ở đỉnh · Confirm 48,20, chưa qua");
  await expect(pair).toContainText("Đã đo: phân kỳ MACD, RSI ngày không khác ngày thường rõ");
  await expect(pair.getByRole("button")).toHaveCount(0);  // the story and the alert wait behind the line
  await pair.locator("summary").click();
  await expect(pair.getByRole("button")).toHaveCount(1);
  await expect(pair).toContainText("RSI ngày lại thấp hơn (74,1 rồi 66,0)");
  await expect(canvas).toHaveAttribute("data-divergence", "4");  // the price and Confirm lines are shared by MACD and RSI
  if (process.env.SHOT) await canvas.screenshot({ path: process.env.SHOT });
  await pair.getByRole("button", { name: "Đặt cảnh báo FPT dưới 48,20" }).click();
  await expect(pair).toContainText("Đã đặt cảnh báo FPT ≤ 48,20");
  const alerts = box.getByRole("region", { name: "Cảnh báo giá" });
  await alerts.getByRole("button", { name: "Xóa cảnh báo FPT ≤ 48.2" }).click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await draw.getByRole("button", { name: "Phân kỳ RSI" }).click();
  await expect(canvas).toHaveAttribute("data-divergence", "3");
  await expect(pair.locator("summary")).toHaveText("MACD, ở đỉnh · Confirm 48,20, chưa qua");
  await draw.getByRole("button", { name: "Phân kỳ MACD" }).click();
  await expect(canvas).toHaveAttribute("data-divergence", "0");
  await expect(pair).toHaveCount(0);  // text and drawing go together
  await draw.getByRole("button", { name: "Phân kỳ MACD" }).click();
  await expect(pair).toHaveCount(1);
  await box.getByRole("radio", { name: "Tuần" }).click();
  await expect(pair).toHaveCount(0);
});

test("a weekly MACD divergence is drawn on the price and on the MACD, with an alert at its Confirm level (DHE cao cấp, Bài 02, 28/12/2026)", async ({ page }) => {
  await openTrend(page);
  const { bars } = await page.evaluate(() => fetch("/api/internal/trend/chart/FPT/1W").then((r) => r.json())) as { bars: { t: string }[] };
  const [a, mid, z, last] = [-9, -6, -3, -1].map((i) => bars.at(i)!.t);
  await page.route("**/api/internal/trend/divergence/*/1W", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-2), interval: "1W", index: false, reason: null, bar: last, last, rsi: { high: null, low: null }, macd: { high: null,
    low: { kind: "low", known: last, passed: null, passed_t: null, confirm: { t: mid, on: mid, price: "57.30" }, points: [{ t: a, on: a, price: 51, value_t: a, value: -0.1 }, { t: z, on: z, price: 50, value_t: z, value: -0.05 }] } } } }));
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), canvas = box.getByTestId("tb-canvas");
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const pair = box.getByRole("group", { name: "Phân kỳ tuần" });
  await expect(pair).toHaveCount(0);  // the weekly chart only
  await box.getByRole("radio", { name: "Tuần" }).click();
  await pair.locator("summary").click();
  await expect(pair).toContainText("chưa có phiên nào đóng cửa trên mốc này");
  await expect(canvas).toHaveAttribute("data-divergence", "3");
  if (process.env.SHOT_MACD) await canvas.screenshot({ path: process.env.SHOT_MACD });
  await pair.getByRole("button", { name: "Đặt cảnh báo FPT trên 57,30" }).click();
  await expect(pair).toContainText("Đã đặt cảnh báo FPT ≥ 57,30");
  await box.getByRole("region", { name: "Cảnh báo giá" }).getByRole("button", { name: "Xóa cảnh báo FPT ≥ 57.3" }).click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("group", { name: "Vẽ trên biểu đồ" }).getByRole("button", { name: "Phân kỳ MACD" }).click();
  await expect(canvas).toHaveAttribute("data-divergence", "0");
});

test("the averages are drawn on the daily and weekly charts with the lesson's state (DHE Bài 03, 27/12/2026)", async ({ page }) => {
  const h = { n: 900, windows: 120, median: -0.0121, usual: -0.0051, won: 0.42, usual_won: 0.46, gap: -0.007, verdict: "yes" };
  const points = [{ t: "2026-10-19", p: 60 }, { t: "2026-10-23", p: 61 }];
  await page.route("**/api/internal/trend/averages/*/*", (route) => {
    const [symbol, frame] = route.request().url().split("/").slice(-2), weekly = frame === "1W";
    return route.fulfill({ json: { symbol, frame, reason: null, bar: weekly ? "2026-10-19" : "2026-10-23", close: 58, cross: weekly ? null : { kind: "down", on: "2026-09-07" },
      lines: (weekly ? [6, 10] : [20, 50, 200]).map((n) => ({ n, points: weekly ? [{ t: "2026-10-12", p: 60 }, { t: "2026-10-19", p: 61 }] : points, now: 61, away: -0.0492 })),
      state: weekly ? "down" : null, since: weekly ? "2026-09-14" : null, record: weekly ? { id: "week_down", lesson: "Bài 03", scope: "stocks", expect: "worse", text: "x", h: { "20": h, "60": h }, verdict: "yes" } : null } });
  });
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), canvas = box.getByTestId("tb-canvas");
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const lines = box.getByRole("group", { name: "Đường trung bình" });
  await expect(lines.locator("summary")).toHaveText("giá dưới MA20, MA50, MA200");
  await expect(lines.getByTestId("ma-state")).toContainText("MA50 cắt xuống dưới MA200 ngày 07/09/2026");
  await expect(canvas).toHaveAttribute("data-averages", "3");
  await box.getByRole("radio", { name: "Tuần" }).click();
  await expect(lines.getByTestId("ma-state")).toContainText("Xác nhận giảm từ tuần 14/09/2026");
  await expect(lines.locator("summary")).toHaveText("Xác nhận giảm · giá dưới MA6, MA10");
  await expect(lines).toContainText("Đã đo: kém hơn thường sau 20 phiên");
  await expect(box.getByTestId("chart-notes")).toContainText("Đã đo: 20 phiên sau khi cổ phiếu có MA tuần xác nhận giảm");
  await expect(canvas).toHaveAttribute("data-averages", "2");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("group", { name: "Vẽ trên biểu đồ" }).getByRole("button", { name: "Đường trung bình" }).click();
  await expect(canvas).toHaveAttribute("data-averages", "0");
  await box.getByRole("radio", { name: "Tháng" }).click();
  await expect(lines).toHaveCount(0);
});

test("the weekly chart shades the range of a hinge candle and says what a break up led to (DHE Bài 07, 27/12/2026)", async ({ page }) => {
  await openTrend(page);
  const { bars } = await page.evaluate(() => fetch("/api/internal/trend/chart/FPT/1W").then((r) => r.json())) as { bars: { t: string }[] };
  const from = bars.at(-7)!.t, out = bars.at(-2)!.t, dmy = (t: string) => t.split("-").reverse().join("/");  // weeks the chart has
  await page.route("**/api/internal/trend/hinge/*", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-1), index: false, reason: null, bar: out, close: 56,
    hinge: { state: "up", from, high: 54, low: 50, range: 0.08, weeks: 4, out } } }));
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), canvas = box.getByTestId("tb-canvas");
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const hinge = box.getByRole("group", { name: "Nến bản lề tuần" });
  await expect(hinge).toHaveCount(0);  // the weekly chart only
  await box.getByRole("radio", { name: "Tuần" }).click();
  await expect(hinge.locator("summary")).toHaveText(`vượt lên trên vùng 50,00 đến 54,00 ở tuần ${dmy(out)}`);
  await hinge.locator("summary").click();
  await expect(hinge.locator("p").first()).toBeVisible();
  await expect(hinge.getByTestId("hinge-state")).toContainText(`FPT đóng cửa vượt lên trên vùng 50,00 đến 54,00 (rộng 8,0%) của nến tuần ${dmy(from)} ở tuần ${dmy(out)}`);
  await expect(hinge).toContainText("ngược với bài");
  await expect(box.getByTestId("chart-notes")).toContainText("số liệu lại ngược");
  await expect(canvas).toHaveAttribute("data-bands", "1");
  if (process.env.SHOT) await canvas.screenshot({ path: process.env.SHOT });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("group", { name: "Vẽ trên biểu đồ" }).getByRole("button", { name: "Nến bản lề" }).click();
  await expect(hinge).toHaveCount(0);
  await expect(canvas).toHaveAttribute("data-bands", "0");
});

test("the weekly chart draws the 20-week Donchian channel and says how wide it is (DHE cao cấp, Bài 02, 28/12/2026)", async ({ page }) => {
  await openTrend(page);
  const { bars } = await page.evaluate(() => fetch("/api/internal/trend/chart/FPT/1W").then((r) => r.json())) as { bars: { t: string }[] };
  const line = (p: number) => bars.slice(-12, -1).map((b, i) => ({ t: b.t, p: p + (i > 5 ? 1 : 0) }));
  await page.route("**/api/internal/trend/donchian/*", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-1), index: false, frame: route.request().url().includes("frame=1D") ? "1D" : "1W", reason: null, bar: bars.at(-2)!.t, close: 58,
    channel: { upper: 60, middle: 55, lower: 50, width: 0.2, narrower: 0.12, size: "narrow", out: null, out_size: null, lines: { upper: line(60), middle: line(55), lower: line(50) } },
    level: { upper: 1, lower: 14 }, break: route.request().url().includes("frame=1D") ? { way: "up", on: "2026-10-20", ago: 5, edge: 57, level: 12, body: "big", back: "2026-10-22", inside: true, hot: true, rsi: 74 } : { way: "up", on: "2026-10-05", ago: 2, edge: 57, level: 5, body: "big", back: null, inside: false, hot: null, rsi: 72 },
    middle: route.request().url().includes("frame=1D") ? { way: "down", on: "2026-10-22", ago: 3, middle: 55, upper: 60, lower: 50 } : { way: "up", on: "2026-10-05", ago: 2, middle: 55, upper: 60, lower: 50 } } }));
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), canvas = box.getByTestId("tb-canvas");
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const channel = box.getByRole("group", { name: "Kênh Donchian 20 tuần" });
  const daily = box.getByRole("group", { name: "Kênh Donchian 20 phiên" }), chooser = box.getByRole("group", { name: "Vẽ trên biểu đồ" }).getByRole("button", { name: "Kênh Donchian" });
  await expect(chooser).toHaveAttribute("aria-pressed", "false");  // hidden on the daily chart until asked for
  await expect(daily).toHaveCount(0);
  await chooser.click();
  await expect(daily).toContainText("vượt kênh hẹp ở khung ngày thì kém hơn thường");
  await expect(daily.locator("summary")).toContainText("vượt cạnh trên 20/10, nay đã về dưới");  // Elliott, Bài 14
  await daily.locator("summary").click();
  await expect(daily).toContainText("57% trong 1.824 lần đóng cửa lại dưới mức cũ trong 10 phiên sau");
  await expect(daily.locator("summary")).toContainText("RSI 74 lúc vượt cạnh ngang: kém hơn thường");  // Chuyên đề Donchian
  await expect(daily).toContainText("chạm cạnh đó trước cạnh kia ở 56% trong 7.317 lần");
  await expect(daily).toContainText("Đừng nhầm với vượt đỉnh cũ lúc RSI từ 70");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await expect(channel).toHaveCount(0);
  await box.getByRole("radio", { name: "Tuần" }).click();
  await expect(channel.locator("summary")).toHaveText("50,00 đến 60,00 · đang hẹp · vượt cạnh trên tuần 05/10");
  await expect(channel).toContainText("Tuần bắt đầu 05/10/2026 đóng cửa trên cạnh trên 57,00");
  await expect(channel).toContainText("57% trong 396 lần đóng cửa lại dưới mức cũ trong 10 tuần sau");
  await expect(channel).toContainText("RSI tuần đó là 72.");
  await expect(channel).toContainText("66% trong 1.939 lần");
  await expect(channel).toContainText("Kênh đang hẹp: 12% số tuần");
  await expect(channel).toContainText("đường giữa không phải chỗ đỡ");
  await expect(canvas).toHaveAttribute("data-donchian", "3");
  if (process.env.SHOT_DC) await canvas.screenshot({ path: process.env.SHOT_DC });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("group", { name: "Vẽ trên biểu đồ" }).getByRole("button", { name: "Kênh Donchian" }).click();
  await expect(channel).toHaveCount(0);
  await expect(canvas).toHaveAttribute("data-donchian", "0");
});

test("the daily chart says how deep the dip went and sets an alert at MA30 (DHE cao cấp, Bài 03, 28/12/2026)", async ({ page }) => {
  await page.route("**/api/internal/trend/pullback/*", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-1), index: false, reason: null, bar: "2026-10-23",
    now: { order: "up", green: false, close: 58, fast: 59.1, middle: 58.6, base: 55.45, dip: { from: "2026-10-20", end: null, depth: "near", base_at: null, sessions: null },
      lows: { running: 49.3, past: [{ from: "2026-09-20", end: "2026-09-25", low: 52.1 }], count: 41, usual: [47.2, 58.9] } } } }));
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const dip = box.getByRole("group", { name: "Nhịp chỉnh" });
  await expect(dip).toContainText("Đang có nhịp chỉnh từ ngày 20/10/2026: mới chạm EMA6, MA10");
  await expect(dip.locator("summary")).toHaveText("đang chỉnh từ 20/10/2026, mới chạm EMA6, MA10");
  await dip.locator("summary").click();
  await expect(dip).toContainText("Nửa giữa của 41 nhịp chỉnh đã xong của mã này xuống tới RSI 47,2 đến 58,9");  // Elliott, Bài 22
  await dip.getByRole("button", { name: "Đặt cảnh báo FPT dưới 55,45" }).click();
  await expect(dip).toContainText("Đã đặt cảnh báo FPT ≤ 55,45");
  await box.getByRole("region", { name: "Cảnh báo giá" }).getByRole("button", { name: "Xóa cảnh báo FPT ≤ 55.45" }).click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("radio", { name: "Tuần" }).click();
  await expect(dip).toHaveCount(0);  // the daily chart only
});

test("the daily chart tells the bounce of a fall under the dip, and not once the averages stack up (Elliott, Bài 16, 30/12/2026)", async ({ page }) => {
  const bounce = { from: "2026-10-14", end: "2026-10-20", depth: "near", base_at: null, sessions: 3 };
  await page.route("**/api/internal/trend/pullback/*", (route) => { const symbol = route.request().url().split("/").at(-1); return route.fulfill({ json: { symbol, index: false, reason: null, bar: "2026-10-23",
    now: { lows: { running: null, past: [], count: 0, usual: null }, order: symbol === "FPT" ? "down" : "up", green: false, close: 52, fast: 53, middle: 53.6, base: 57.25, dip: null, bounce, fall: symbol === "FPT" ? { from: "2026-09-18", sessions: 25, whole: true } : null } } }); });
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), line = box.getByRole("group", { name: "Nhịp hồi" });
  await expect(box.getByRole("group", { name: "Nhịp chỉnh" })).toBeVisible();
  await expect(line).toHaveCount(0);
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  await expect(line.locator("summary")).toHaveText("lớp giảm đã 25 phiên · đỏ lại ngày 20/10/2026, mới chạm EMA6, MA10");
  await expect(line).toContainText("không còn rõ từ 7/2021");
  await line.locator("summary").click();
  await expect(line).toContainText("Đã lâu không có nghĩa là sắp hết");
  await expect(line).toContainText("Nhịp hồi gần nhất từ ngày 14/10/2026, nến đỏ lại ngày 20/10/2026");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the daily chart tells the step of the three lines in phase, with what was measured (Elliott, Bài 17, 30/12/2026)", async ({ page }) => {
  await page.route("**/api/internal/trend/pullback/*", (route) => { const symbol = route.request().url().split("/").at(-1); return route.fulfill({ json: { symbol, index: symbol !== "FPT", reason: null, bar: "2026-10-23",
    now: { lows: { running: null, past: [], count: 0, usual: null }, order: "up", green: true, close: 60, fast: 59, middle: 58, base: 55, dip: null, bounce: null, fall: null },
    phase: symbol === "FPT" ? { side: "up", step: 3, since: "2026-10-12", at: "2026-10-21", macd: "up", long: "up" } : { side: null, step: null, since: null, at: null, macd: "up", long: "down" } } }); });
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), line = box.getByRole("group", { name: "Ba đường đồng pha" });
  await expect(line.locator("summary")).toHaveText("chưa đồng pha, MACD tăng, Stochastic dài giảm");
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  await expect(line.locator("summary")).toHaveText("cùng tăng, bước 3 từ 21/10/2026");
  await expect(line).toContainText("không còn rõ từ 7/2021");
  await line.locator("summary").click();
  await expect(line).toContainText("cắt lên lại ngày 21/10/2026");
  await box.getByTestId("chart-notes").locator("summary").click();
  await expect(box.getByTestId("chart-notes")).toContainText("2.477 lần");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the daily chart tells a neckline that is waited for, with an alert at it, and nothing without a shape (Elliott, Bài 18, 30/12/2026)", async ({ page }) => {
  await page.route("**/api/internal/trend/pullback/*", (route) => { const symbol = route.request().url().split("/").at(-1); return route.fulfill({ json: { symbol, index: symbol !== "FPT", reason: null, bar: "2026-10-23",
    now: { lows: { running: null, past: [], count: 0, usual: null }, order: "up", green: true, close: 60, fast: 59, middle: 58, base: 55, dip: null, bounce: null, fall: null }, phase: null,
    neck: symbol === "FPT" ? { kind: "high", state: "waiting", left: "2026-07-01", head: "2026-08-05", right: "2026-09-16", neck: 52.4, edge: 60.1, on: null, sessions: 8 } : null } }); });
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), line = box.getByRole("group", { name: "Đường cổ" });
  await expect(box.getByRole("group", { name: "Nhịp chỉnh" })).toBeVisible();
  await expect(line).toHaveCount(0);
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  await expect(line.locator("summary")).toHaveText("vai đầu vai đang chờ, đường cổ 52,40");
  await expect(line).toContainText("không còn rõ từ 7/2021");
  await line.locator("summary").click();
  await expect(line.getByRole("button", { name: "Đặt cảnh báo FPT dưới 52,40" })).toBeVisible();
  await box.getByTestId("chart-notes").locator("summary").click();
  await expect(box.getByTestId("chart-notes")).toContainText("49% về sau thủng đường cổ");
  await expect(box.getByTestId("chart-notes")).toContainText("1H 35%, 2H 8%, 3H 1%, 4H 0%");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the hourly chart tells the averages, the divergences and the three lines in phase, and what was measured of them (30/12/2026)", async ({ page }) => {
  await openTrend(page);
  const { bars } = await page.evaluate(() => fetch("/api/internal/trend/chart/FPT/1H").then((r) => r.json())) as { bars: { t: number }[] };
  const last = bars.at(-1)!.t, first = bars[0].t, on = "2026-10-23T14:00:00";
  const pair = { kind: "low", known: on, passed: null, passed_t: null, confirm: { t: first, on: "2026-10-21T10:00:00", price: "48.20" }, points: [{ t: first, on: "2026-10-20T09:00:00", price: 45, value_t: first, value: -1.2 }, { t: last, on: "2026-10-22T13:00:00", price: 44, value_t: last, value: -0.8 }] };
  await page.route("**/api/internal/trend/averages/*/1H", (route) => route.fulfill({ json: { symbol: "FPT", frame: "1H", reason: null, bar: on, close: 46, state: null, since: null, record: null, cross: { kind: "down", on: "2026-10-19T11:00:00" },
    lines: [{ n: 20, points: [], now: 47, away: -0.02 }, { n: 50, points: [], now: 48, away: -0.04 }, { n: 200, points: [], now: null, away: null }] } }));
  await page.route("**/api/internal/trend/divergence/*/1H", (route) => route.fulfill({ json: { symbol: "FPT", interval: "1H", index: false, reason: null, bar: on, last, macd: { high: null, low: pair }, rsi: { high: null, low: null } } }));
  await page.route("**/api/internal/trend/hour-phase/*", (route) => route.fulfill({ json: { symbol: "FPT", index: false, reason: null, bar: on, phase: { side: "down", step: 2, since: "2026-10-22T10:00:00", at: "2026-10-23T13:00:00", macd: "down", long: "down" } } }));
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  await box.getByRole("radio", { name: "1 giờ" }).click();
  await expect(box.getByRole("group", { name: "Đường trung bình" }).locator("summary")).toContainText("giá dưới MA20, MA50");
  const parted = box.getByRole("group", { name: "Phân kỳ 1 giờ" }), phase = box.getByRole("group", { name: "Ba đường đồng pha" });
  await expect(parted).toContainText("Confirm 48,20, chưa qua");
  await expect(parted).toContainText("phân kỳ MACD 1 giờ không khác lúc bình thường rõ");
  await expect(phase.locator("summary")).toHaveText("cùng giảm, bước 2 từ 13:00 23/10/2026");
  await expect(box.getByRole("group", { name: "Nhịp chỉnh", exact: true })).toHaveCount(0);  // by day only
  await box.getByTestId("chart-notes").locator("summary").click();
  await expect(box.getByTestId("chart-notes")).toContainText("Dòng này chưa có số đo ở khung 1 giờ");
  await expect(box.getByTestId("chart-notes")).toContainText("203 lần ở đáy trên nến giờ");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the daily chart tells an island first and the gap no close went through, with an alert at its edge (Elliott, Bài 19, 30/12/2026)", async ({ page }) => {
  await page.route("**/api/internal/trend/pullback/*", (route) => { const symbol = route.request().url().split("/").at(-1); return route.fulfill({ json: { symbol, index: symbol !== "FPT", reason: null, bar: "2026-10-23",
    now: { lows: { running: null, past: [], count: 0, usual: null }, order: "up", green: true, close: 60, fast: 59, middle: 58, base: 55, dip: null, bounce: null, fall: null }, phase: null, neck: null,
    gaps: symbol === "FPT" ? { close: 60, gap: { way: "up", on: "2026-09-16", low: 52.4, high: 53.1, sessions: 26 }, island: { kind: "top", from: "2026-10-14", to: "2026-10-16", on: "2026-10-19", sessions: 4, back: null } } : null } }); });
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), line = box.getByRole("group", { name: "Khoảng trống giá" });
  await expect(box.getByRole("group", { name: "Nhịp chỉnh" })).toBeVisible();
  await expect(line).toHaveCount(0);
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  await expect(line.locator("summary")).toHaveText("ốc đảo đỉnh, rời đảo ngày 19/10/2026");
  await expect(line).toContainText("không còn rõ từ 7/2021");
  await line.locator("summary").click();
  await expect(line).toContainText("Gap lên ngày 16/09/2026, vùng 52,40 đến 53,10");
  await expect(line.getByRole("button", { name: "Đặt cảnh báo FPT dưới 52,40" })).toBeVisible();
  await box.getByTestId("chart-notes").locator("summary").click();
  await expect(box.getByTestId("chart-notes")).toContainText("không phải hỗ trợ đặc biệt");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("a fall under way tells its depth, its length and the close that would make its low known, with an alert there (Elliott, Bài 06)", async ({ page }) => {
  const h = { n: 645, windows: 43, median: -0.051, usual: -0.021, won: 0.36, usual_won: 0.44, gap: -0.027, verdict: "opposite" };
  await page.route("**/api/internal/trend/swings/*", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-1), turn: 0.1, reason: null, bar: "2026-10-23", state: "mixed",
    since: "2026-09-01", below: null, above: { price: "70.00", state: "up" }, pivots: [], record: null, wave: null, dip: null,
    back: { top: { t: "2026-06-15", price: 80 }, off: 0.234, floor: 0.2, sessions: 92, from: "2016-10-24", past: [{ top: "2022-01-06", back: "2023-08-01", sessions: 390 }] },
    falling: { start: { t: "2026-09-01", price: 50 }, top: { t: "2026-09-15", price: 70 }, low: { t: "2026-10-12", price: 58 }, given: 0.6, sessions: 28, rose: 10, confirm: "63.80", gone: false, below200: true,
      record: { id: "ell_dip_long", lesson: "Elliott, Bài 06", scope: "stocks", expect: "better", text: "x", h: { "20": h, "60": h }, verdict: "opposite" } } } }));
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const marks = box.getByRole("group", { name: "Đỉnh, đáy" });
  await expect(marks.locator("summary")).toHaveText("Xu hướng lẫn lộn · trên 70,00 thì đổi · đang lùi 60% nhịp tăng trước · thấp hơn đỉnh cao nhất 23%");
  await marks.locator("summary").click();
  await expect(marks).toContainText("đã lùi 60% nhịp tăng trước (sâu), kéo dài 28 phiên so với 10 phiên tăng.");
  await expect(marks).toContainText("Khác biệt rõ nhưng ngược với bài. Giá đang dưới MA200");
  await expect(marks).toContainText("Nhịp tăng trước nhanh, trung bình 4,0% một phiên.");  // Bài 08
  await expect(marks).toContainText("Đang thấp hơn 23,4% so với đỉnh cao nhất 80,00 (15/06/2026");  // Bài 24
  await expect(marks).toContainText("đã từ 60 phiên (330 lần): 10% về lại đỉnh trong 60 phiên tiếp theo, 35% trong 250 phiên");
  if (process.env.SHOT_FALL) await marks.screenshot({ path: process.env.SHOT_FALL });
  await marks.getByRole("button", { name: "Đặt cảnh báo FPT trên 63,80" }).click();
  await expect(marks).toContainText("Đã đặt cảnh báo FPT ≥ 63,80");
  const alerts = box.getByRole("region", { name: "Cảnh báo giá" });
  await alerts.getByRole("button", { name: "Xóa cảnh báo FPT ≥ 63.8" }).click();
  await expect(alerts).not.toContainText("63,80");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the daily chart marks the turns, says which close would change the trend, and sets an alert there (DHE Bài 02, 27/12/2026)", async ({ page }) => {
  const h = { n: 100, windows: 40, median: -0.0111, usual: -0.0078, won: 0.46, usual_won: 0.47, gap: -0.0061, verdict: "none" };
  await page.route("**/api/internal/trend/swings/*", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-1), turn: 0.1, reason: null, bar: "2026-10-23", state: "down",
    since: "2026-09-01", below: null, above: { price: "66.20", state: "mixed" }, pivots: [{ kind: "high", t: "2026-08-03", price: "70", known: "2026-08-10" }, { kind: "low", t: "2026-09-01", price: "50", known: "2026-09-08" }],
    record: { id: "dow_down", lesson: "Bài 02", scope: "stocks", expect: "worse", text: "x", h: { "20": h, "60": h }, verdict: "none" },
    wave: { state: "waiting", before: { t: "2026-08-20", price: 72 }, regained: 0.736, start: { t: "2026-09-01", price: 50 }, top: { t: "2026-09-15", price: 66.2 }, low: { t: "2026-10-01", price: 54 }, given: 0.753, gap: 0.05, passed: null, sessions: null, fell: false },
    dip: { start: { t: "2026-09-01", price: 50 }, top: { t: "2026-09-15", price: 66.2 }, low: { t: "2026-10-01", price: 54 }, given: 0.753, gap: 0.05, gap_known: 0.08, sessions: 9 } } }));
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  const marks = box.getByRole("group", { name: "Đỉnh, đáy" });
  await expect(marks.getByTestId("sw-state")).toContainText("Xu hướng giảm từ 01/09/2026");
  await expect(marks).toContainText("Đã đo: không khác thường rõ sau 60 phiên");
  // the chart comes before every state, and the records wait behind one button (spec 2026-12-28-gom-chu-bieu-do-design.md)
  const notes = box.getByTestId("chart-notes"), told = notes.getByText("Không thấy khác biệt rõ"), top = async (l: typeof marks) => (await l.boundingBox())!.y;
  expect(await top(box.getByTestId("tb-canvas"))).toBeLessThan(await top(marks));
  expect(await top(marks)).toBeLessThan(await top(notes));
  await expect(told).toBeHidden();
  await notes.locator("summary").click();
  await expect(told).toBeVisible();
  await expect(notes.getByRole("heading", { name: "Đỉnh, đáy" })).toBeVisible();
  if (process.env.SHOT_NOTES) { await page.setViewportSize({ width: 1440, height: 900 }); await notes.locator("summary").click(); await box.screenshot({ path: process.env.SHOT_NOTES });
    await notes.locator("summary").click(); await box.screenshot({ path: process.env.SHOT_NOTES.replace(".png", "-open.png") }); await page.setViewportSize({ width: 375, height: 900 }); }
  await expect(box.getByTestId("tb-canvas")).toHaveAttribute("data-overlay", "2");
  await expect(marks.locator("summary")).toHaveText("Xu hướng giảm · trên 66,20 thì đổi · chờ vượt đỉnh sóng 1 ở 66,20");
  await marks.locator("summary").click();
  await expect(marks).toContainText("sóng 2 lùi lại 75%, về 54,00 (01/10/2026)");
  await expect(marks).toContainText(/về 54,00 \(01\/10\/2026\), lùi 75% nhịp tăng trước \(sâu\)/);
  await marks.getByRole("button", { name: "Đặt cảnh báo FPT trên 66,20" }).click();
  await expect(marks).toContainText("Đã đặt cảnh báo FPT ≥ 66,20");
  const alerts = box.getByRole("region", { name: "Cảnh báo giá" });
  await expect(alerts.getByRole("list", { name: "Danh sách cảnh báo" })).toContainText("FPT ≥ 66,20");
  await alerts.getByRole("button", { name: "Xóa cảnh báo FPT ≥ 66.2" }).click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("group", { name: "Vẽ trên biểu đồ" }).getByRole("button", { name: "Đỉnh, đáy" }).click();
  await expect(marks).toHaveCount(0);
  await expect(box.getByTestId("tb-canvas")).toHaveAttribute("data-overlay", "0");
  await box.getByRole("radio", { name: "Tuần" }).click();
  await expect(box.getByRole("group", { name: "Đỉnh, đáy" })).toHaveCount(0);
});

test("Xu hướng opens on what was measured, with the charts and the unmeasured parts a tab away", async ({ page }) => {
  await page.goto("/trend");
  const rules = page.getByRole("region", { name: "Mã theo dõi theo các quy tắc có kết quả rõ" }), board = page.getByRole("region", { name: "Bảng giá và biểu đồ" });
  await expect(rules).toBeVisible();
  await expect(board).toBeHidden();
  await page.getByRole("tab", { name: "Tra một mã" }).click();
  await expect(board).toBeVisible();
  await expect(rules).toBeHidden();
  await page.getByRole("tab", { name: "Tham khảo" }).click();
  await expect(page.getByText(/RSI ngày từ 70 không phải lý do để bán; RSI ngày hoặc tuần/)).toBeVisible();
  await expect(page.getByTestId("frames-notes")).toContainText("Khung H4 và H1 chưa đo được");
  await expect(page.getByRole("region", { name: "Đáy nhịp và kênh tăng" })).toBeVisible();
});

test("a ticker in the measured tables opens its own chart, in the frame of its table, and Back returns to the table", async ({ page }) => {
  const flat = { close: 100, flat: true, kept: 0.031, change: 0.012, low: 95, high: 108, sessions: 12, week_changes: 5 };
  await page.route("**/api/internal/trend/flat", (route) => route.fulfill({ json: { date: "2026-12-25", checked: 59, short: [], missing: [], held: [], rows: [{ symbol: "FPT", ...flat }] } }));
  const none = { waiting: [], passed: [], older: [] }, point = { t: "2026-08-03", on: "2026-08-05", price: 21, value_t: "2026-08-10", value: -1.2 };
  const found = { older: [], passed: [],
    waiting: [{ symbol: "FPT", close: 74, gap: 0.01, kind: "low", known: "2026-10-20", passed: null, passed_t: null, points: [point, point], confirm: { t: "2026-08-31", on: "2026-09-03", price: "75.00" } }] };
  await page.route("**/api/internal/trend/divergences", (route) => route.fulfill({ json: { date: "2026-12-25", checked: 59, missing: [], held: [], hours: { bar: "2026-12-25T14:00:00", checked: 59, missing: [] },
    kinds: { "macd-day": none, "rsi-week": none, "rsi-day": none, "rsi-hour": none, "macd-week": found, "macd-hour": found } } }));
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/trend");
  const board = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), chart = board.getByRole("group", { name: "Biểu đồ FPT" });
  const pairs = page.getByRole("region", { name: "Mã có phân kỳ" }).getByRole("link", { name: "FPT" });
  await pairs.click();  // the chart is drawn for the first time
  await expect(chart).toBeInViewport();
  await expect(board.getByRole("radio", { name: "Tuần" })).toBeChecked();
  await page.goBack();
  await expect(pairs).toBeInViewport();
  await expect(board).toBeHidden();
  await page.getByRole("button", { name: "MACD 1 giờ (1)" }).click();
  await pairs.click();
  await expect(board.getByRole("radio", { name: "1 giờ" })).toBeChecked();
  await page.goBack();
  await expect(board).toBeHidden();
  await page.getByRole("region", { name: "Mã đang đi ngang" }).getByRole("link", { name: "FPT" }).click();  // already drawn
  await expect(chart).toBeInViewport();
  await expect(board.getByRole("radio", { name: "Ngày" })).toBeChecked();
  await page.reload();
  await expect(chart).toBeInViewport();
  await board.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /VN-Index|VNINDEX/ }).first().click();
  await page.getByRole("tab", { name: "Đã đo được" }).click();
  await page.getByRole("region", { name: "Mã đang đi ngang" }).getByRole("link", { name: "FPT" }).click();  // the same address as before
  await expect(chart).toBeVisible();
});

test("a ticker's daily chart says how deep falls from such a high went (DHE cao cấp, Bài 05, 28/12/2026)", async ({ page }) => {
  await page.route("**/api/internal/trend/top/*", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-1), kept: true,
    top: { on: "2026-08-10", price: 80, known_on: "2026-09-01", known_price: 71.5, low: 60, low_on: "2026-10-05", fell: -0.1608, ago: 38, bar: "2026-10-23", close: 65, away: -0.1875, rsi: 83, group: "80" } } }));
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  const box = page.getByRole("region", { name: "Bảng giá và biểu đồ" }), fall = box.getByRole("group", { name: "Nhịp giảm từ đỉnh" });
  await expect(box.getByRole("group", { name: "Đỉnh, đáy" })).toBeVisible();
  await expect(fall).toHaveCount(0);  // VN-Index: measured on tickers only
  await box.getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
  await expect(fall.locator("summary")).toHaveText("Đỉnh 80,00 · đã giảm thêm sâu nhất 16,1%");
  await expect(fall).toContainText("Đỉnh gần nhất 80,00 (10/08/2026), RSI tháng quanh đỉnh 83");
  await expect(fall).toContainText("70% số đỉnh giảm thêm từ 20% trong 250 phiên");
  await box.getByTestId("chart-notes").locator("summary").first().click();
  await expect(box.getByRole("table", { name: "Độ sâu theo RSI tháng" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the reference tab opens with one conclusion and keeps the long record behind its button (28/12/2026)", async ({ page }) => {
  await openTrend(page);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.getByRole("tab", { name: "Tham khảo" }).click();
  await expect(page.getByText("RSI ngày từ 70 không phải lý do để bán; RSI ngày hoặc tuần")).toBeVisible();
  const notes = page.getByTestId("frames-notes");
  await expect(notes.getByText(/đo 883 lần trên VN100/)).toBeHidden();
  await notes.locator("summary").click();
  await expect(notes.getByText(/đo 883 lần trên VN100/)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
