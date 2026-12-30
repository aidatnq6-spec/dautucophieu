import { type BrowserContext, type Page, expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Kiểm tra cách đếm của bạn (spec 2026-12-28-song-elliott-design.md, bước 3).
const LEAD = 9;
const TURNS = [100, 120, 105, 150, 118, 160];  // the fourth wave falls into the first, the lengths neither shrink nor grow

async function start(page: Page, context: BrowserContext, turns: number[], step = 10) {
  await signIn(context);
  await page.setViewportSize({ width: 1440, height: 1000 });
  const levels = turns.flatMap((p, k) => (k === 0 ? [p] : Array.from({ length: step }, (_, i) => turns[k - 1] + ((p - turns[k - 1]) * (i + 1)) / step)));
  await page.route("**/api/internal/trend/chart/FPT/1D", async (route) => {
    const real = await (await route.fetch()).json();
    // the real days, which the other lines of the chart share; the nine before the count stay level
    const bars = real.bars.map((b: { t: string }, i: number) => { const p = i < LEAD ? 110 : levels[i - LEAD]; return { t: b.t, o: String(p), h: String(p + 0.5), l: String(p - 0.5), c: String(p), v: 1000 + i }; });
    await route.fulfill({ json: { ...real, bars } });
  });
  const open = async () => {
    await page.goto("about:blank");  // else the same address is not read again
    await page.goto("/trend#tra-ma");
    await page.getByRole("region", { name: "Bảng giá và biểu đồ" }).getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
    await expect(page.getByTestId("tb-chart-caption")).toContainText("60 nến");
    await expect(page.getByTestId("tb-canvas")).toHaveAttribute("data-ready", "1D");
  };
  await open();
  const box = page.getByRole("group", { name: "Biểu đồ FPT" }), canvas = box.getByTestId("tb-canvas"), count = box.getByRole("group", { name: "Cách đếm của bạn" });
  const press = async (i: number, side: "top" | "bottom") => {
    // 60 candles and 3 empty places over the width of the price pane; its right scale takes the rest
    const pane = (await canvas.locator("table tr").first().locator("td").nth(1).boundingBox())!;
    await page.mouse.click(pane.x + (pane.width * (i + LEAD + 0.5)) / 63, pane.y + pane.height * (side === "top" ? 0.03 : 0.95));
  };
  return { open, box, count, press };
}

test("the owner picks the points of a count, sees which rule breaks, takes one back, and finds it kept", async ({ page, context }) => {
  const { open, box, count, press } = await start(page, context, TURNS);
  await expect(count).toHaveCount(0);
  await box.getByRole("button", { name: "Đếm sóng" }).click();
  await expect(count).toContainText("Bấm vào điểm 0");
  for (const [k, i] of [0, 10, 20, 30, 40].entries()) {
    await press(i, k % 2 ? "top" : "bottom");
    await expect(count.getByRole("status")).toContainText(`Bấm vào điểm ${k + 1}`);
  }
  const found = count.getByRole("list", { name: "Kết quả kiểm tra" });
  await expect(found).toContainText("Chờ: Sóng 4 về 117,50");
  await expect(count).toContainText(/0: 99,50 \([\d/]+\) · 1: 120,50 \([\d/]+\) · 2: 104,50/);
  await expect(count).toContainText("chưa phạm nguyên tắc nào");
  await press(20, "top");
  await expect(count.getByRole("alert")).toContainText("Điểm 5 phải nằm sau điểm 4");
  await press(50, "top");
  await expect(found).toContainText("Sóng 3 không ngắn nhất");
  await expect(count).toContainText("không khớp sóng đẩy, cũng không khớp sóng chéo, phạm 1 nguyên tắc");
  await expect(box.getByRole("button", { name: "Con trỏ" })).toHaveAttribute("aria-pressed", "true");  // six points: the chart scrolls again
  await expect(box.getByRole("list", { name: "Hình vẽ" })).toHaveCount(0);  // no drawing was saved
  await expect(found).toContainText(/RSI ngày cao nhất trong sóng 1, 3, 5: (thiếu|\d+,\d); \d+,\d; \d+,\d\. Thấp nhất quanh điểm 2, 4: \d+,\d; \d+,\d\./);  // Bài 10
  await expect(found).toContainText("nên đây không phải lý do để bỏ cách đếm");
  if (process.env.SHOT_COUNT) await box.screenshot({ path: process.env.SHOT_COUNT });
  await count.getByRole("button", { name: "Bỏ điểm cuối" }).click();
  await expect(count).toContainText("Sóng 3 không được ngắn nhất: cần đủ điểm 5");
  await open();
  await expect(count).toContainText("4: 117,50");  // kept on this browser
  await page.setViewportSize({ width: 375, height: 900 });
  if (process.env.SHOT_COUNT) await count.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-phone.png") });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("radio", { name: "Tuần" }).click();
  await expect(box.getByRole("button", { name: "Đếm sóng" })).toHaveCount(0);  // the daily chart only
  await expect(count).toHaveCount(0);
  await box.getByRole("radio", { name: "Ngày" }).click();
  await count.getByRole("button", { name: "Xóa cách đếm" }).click();
  await expect(count).toHaveCount(0);
});

test("a count whose fourth wave enters the first is a diagonal when the waves shrink, with its two lines drawn", async ({ page, context }) => {
  const { box, count, press } = await start(page, context, [100, 130, 108, 132, 115, 133]);
  const drawn = async () => Number(await box.getByTestId("tb-canvas").getAttribute("data-overlay"));
  await box.getByRole("button", { name: "Đếm sóng" }).click();
  await press(0, "bottom");
  await expect(count.getByRole("status")).toContainText("Bấm vào điểm 1");
  const before = await drawn();
  for (const [k, i] of [10, 20, 30, 40].entries()) {
    await press(i, k % 2 ? "bottom" : "top");
    await expect(count.getByRole("status")).toContainText(`Bấm vào điểm ${k + 2}`);
  }
  await expect(count).toContainText("chỉ còn hợp lệ nếu là sóng chéo");
  await press(50, "top");
  await expect(count).toContainText("khớp sóng chéo thu hẹp");
  await expect(count).toContainText("Công thức vào lệnh của Bài 20, đã đo");
  await expect.poll(drawn).toBe(before + 7);  // five waves and the lines 1-3 and 2-4
  if (process.env.SHOT_COUNT) await box.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-diagonal.png") });
});

test("the owner picks a correction, sees it named, the edges of its triangle and the two entries, and sets an alert at D (Bài 03)", async ({ page, context }) => {
  const { open, box, count: waves, press } = await start(page, context, [100, 150, 120, 140, 128, 136]);
  const count = box.getByRole("group", { name: "Nhịp chỉnh của bạn" });
  await box.getByRole("button", { name: "Đếm nhịp chỉnh" }).click();
  await expect(count.getByRole("status")).toContainText("Bấm vào điểm 0, nơi sóng trước nhịp chỉnh bắt đầu");
  for (const [k, i] of [0, 10, 20, 30, 40].entries()) {
    await press(i, k % 2 ? "top" : "bottom");
    await expect(count.getByRole("status")).toContainText(`Bấm vào điểm ${["1", "A", "B", "C", "D"][k]}`);
  }
  await expect(count).toContainText("không khớp loại nào của bài");
  await expect(count).toContainText("nếu còn sóng D, E thì bấm thêm");
  await expect(count).toContainText("Cấp độ (Bài 15): nhịp chỉnh dài 30 phiên (khoảng 6 tuần)");
  await press(50, "top");
  await expect(count).toContainText("khớp tam giác thu hẹp");
  await expect(count).toContainText("Bài cấm tam giác ở sóng 2");
  await expect(count).toContainText(/Ba điều kiện của bài: kết cấu khớp tam giác thu hẹp; độ sâu 6\d% sóng trước, đủ 1\/3/);
  await expect(count).toContainText("Điểm vào 1 của bài: đóng cửa trên đường B-D; ở nến mới nhất đường này là 136,50");
  await expect(count).toContainText(/Khối lượng 5 phiên gần nhất bằng \d+% trung bình 50 phiên; bài: cạn dần ở cuối tam giác/);
  await count.getByRole("button", { name: /^Đặt cảnh báo FPT trên 136,50/ }).click();
  await expect(count).toContainText("Đã đặt cảnh báo FPT ≥ 136,50");
  await expect(waves).toHaveCount(0);  // the two counts are kept apart
  if (process.env.SHOT_COUNT) await box.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-correction.png") });
  await open();
  await expect(count).toContainText("khớp tam giác thu hẹp");  // kept on this browser
  await page.setViewportSize({ width: 375, height: 900 });
  if (process.env.SHOT_COUNT) await count.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-correction-phone.png") });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await count.getByRole("button", { name: "Xóa cách đếm" }).click();
  await expect(count).toHaveCount(0);
  const alerts = page.getByRole("region", { name: "Cảnh báo giá" });
  await alerts.getByRole("button", { name: "Xóa cảnh báo FPT ≥ 136.5" }).click();  // the e2e store is shared with the other specs
  await expect(alerts).not.toContainText("136,50");
});

test("a zigzag tells the middle and the edge of its channel and the high B, with an alert at B (Bài 11)", async ({ page, context }) => {
  const { open, box, press } = await start(page, context, [100, 150, 120, 140, 110, 136]);
  const count = box.getByRole("group", { name: "Nhịp chỉnh của bạn" }), drawn = async () => Number(await box.getByTestId("tb-canvas").getAttribute("data-overlay"));
  await box.getByRole("button", { name: "Đếm nhịp chỉnh" }).click();
  await press(0, "bottom");
  await expect(count.getByRole("status")).toContainText("Bấm vào điểm 1");
  const before = await drawn();
  for (const [k, i] of [10, 20, 30, 40].entries()) {
    await press(i, k % 2 ? "bottom" : "top");
    await expect(count.getByRole("status")).toContainText(`Bấm vào điểm ${["A", "B", "C", "D"][k]}`);
  }
  await expect(count).toContainText("khớp zigzag");
  await expect(count).toContainText("tới mốc chốt lời trước 56% số lần");
  await expect.poll(drawn).toBe(before + 7);  // four waves and the three lines of the channel
  await expect(count).toContainText(/Đường giữa kênh \(bài: chỉ theo dõi\): đóng cửa trên đường này, đã có ngày [\d/]+\./);
  await expect(count).toContainText(/Biên trên kênh \(bài: lệnh nhỏ\): đóng cửa trên đường này, đã có ngày [\d/]+\./);
  await expect(count).toContainText("Đỉnh B (bài: xác nhận): đóng cửa trên 140,50");
  await expect(count).toContainText("chờ xác nhận không phải lý do để mua tối đa");
  const first = count.getByRole("group", { name: "Số sóng con của sóng A" }), last = count.getByRole("group", { name: "Số sóng con của nhịp cuối (B đến C)" });  // Bài 13
  await first.getByRole("button", { name: "3 sóng con" }).click();
  await expect(count).toContainText("Phạm: Sóng A có 3 sóng con: loại zigzag");
  await last.getByRole("button", { name: "3 sóng con" }).click();
  await expect(count).toContainText("Đúng: Nhịp cuối có 3 sóng con: là W-X-Y");
  await first.getByRole("button", { name: "5 sóng con" }).click();
  await expect(count).not.toContainText("sóng C không chắc sẽ đến");  // C is there already
  await expect(count).toContainText("nhịp cuối có thể chưa xong");
  await open();
  await expect(first.getByRole("button", { name: "5 sóng con" })).toHaveAttribute("aria-pressed", "true");  // kept on this browser
  await last.getByRole("button", { name: "3 sóng con" }).click();  // a second press takes it back
  await expect(count).not.toContainText("Nhịp cuối");
  await count.getByRole("button", { name: "Đặt cảnh báo FPT trên 140,50" }).click();
  await expect(count).toContainText("Đã đặt cảnh báo FPT ≥ 140,50");
  if (process.env.SHOT_COUNT) await box.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-levels.png") });
  await page.setViewportSize({ width: 375, height: 900 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await count.getByRole("button", { name: "Xóa cách đếm" }).click();
  const alerts = page.getByRole("region", { name: "Cảnh báo giá" });
  await alerts.getByRole("button", { name: "Xóa cảnh báo FPT ≥ 140.5" }).click();  // the e2e store is shared with the other specs
  await expect(alerts).not.toContainText("140,50");
});

test("five waves that fit an impulse name the close that rules them out as a wave 1, and set an alert there (Bài 04)", async ({ page, context }) => {
  const { box, count, press } = await start(page, context, [100, 120, 105, 150, 130, 160]);
  await box.getByRole("button", { name: "Đếm sóng" }).click();
  for (const [k, i] of [0, 10, 20, 30, 40].entries()) {
    await press(i, k % 2 ? "top" : "bottom");
    await expect(count.getByRole("status")).toContainText(`Bấm vào điểm ${k + 1}`);
  }
  await expect(count).not.toContainText("không phải sóng 1");
  await expect(count).toContainText(/Đóng cửa dưới 129,50 \(điểm 4\) thì theo bài, cách đếm này không còn đúng/);  // while the fifth wave runs (Bài 07)
  await expect(count.getByRole("button", { name: "Đặt cảnh báo FPT dưới 129,50" })).toBeVisible();
  await press(50, "top");
  await expect(count).toContainText("khớp sóng đẩy");
  await expect(count).toContainText("phiên bất kỳ cùng xu hướng, cùng khoảng cách là 38% đến 58%");
  await expect(count).not.toContainText("(điểm 4)");
  await expect(count).toContainText("Không có sóng mở rộng: sóng dài nhất (sóng 3)");
  await expect(count).toContainText(/Hoán đổi: sóng 2 lùi 76% trong 10 phiên, sóng 4 lùi 46% trong 10 phiên; khác độ sâu, thời gian gần nhau/);
  await expect(count).toContainText("Đóng cửa dưới 99,50 (điểm 0) thì theo bài, 5 sóng này không phải sóng 1.");
  await count.getByRole("button", { name: "Đặt cảnh báo FPT dưới 99,50" }).click();
  await expect(count).toContainText("Đã đặt cảnh báo FPT ≤ 99,50");
  if (process.env.SHOT_COUNT) await box.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-start.png") });
  await page.setViewportSize({ width: 375, height: 900 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  const alerts = page.getByRole("region", { name: "Cảnh báo giá" });
  await alerts.getByRole("button", { name: "Xóa cảnh báo FPT ≤ 99.5" }).click();  // the e2e store is shared with the other specs
  await expect(alerts).not.toContainText("99,50");
});

test("the temporary channel is drawn from point 3, tells the closes under its two lines, and asks for a new point 3 after a higher candle (Bài 08)", async ({ page, context }) => {
  const { box, count, press } = await start(page, context, [100, 120, 105, 150, 140, 128]);
  const drawn = async () => Number(await box.getByTestId("tb-canvas").getAttribute("data-overlay"));
  await box.getByRole("button", { name: "Đếm sóng" }).click();
  await press(0, "bottom");
  await expect(count.getByRole("status")).toContainText("Bấm vào điểm 1");
  const before = await drawn();
  for (const [k, i] of [10, 20, 30].entries()) {
    await press(i, k % 2 ? "bottom" : "top");
    await expect(count.getByRole("status")).toContainText(`Bấm vào điểm ${k + 2}`);
  }
  await expect.poll(drawn).toBe(before + 6);  // three waves, the line 1-3, the middle and the far line
  await expect(count).toContainText(/Kênh tạm, đường giữa ở nến mới nhất là 165,00, .* Đã đóng cửa dưới đường này ngày [\d/]+: bài coi là báo sớm sóng 4/);
  await expect(count).toContainText(/Kênh tạm, biên dưới ở nến mới nhất là 149,50, .* Đã đóng cửa dưới đường này ngày [\d/]+: bài coi là chắc chắn sóng 3 đã xong/);
  await expect(count).toContainText("52% đến 54% số lần giá vẫn lập đỉnh mới");
  await expect(count).toContainText("sóng 2 lùi 76%, sâu, nên sóng 4 phải nông: 0,236 đến 0,382 lần sóng 3, từ 139,64 xuống 132,93.");  // Bài 13
  await expect(count).toContainText("Sóng 2 kéo dài 10 phiên, không ngắn hơn sóng 1 (10 phiên): bài cho sóng 4 nhanh hơn sóng 2.");
  if (process.env.SHOT_COUNT) await box.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-channel.png") });
  await page.setViewportSize({ width: 375, height: 900 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await page.setViewportSize({ width: 1440, height: 1000 });
  await count.getByRole("button", { name: "Bỏ điểm cuối" }).click();
  await expect(count).not.toContainText("Kênh tạm");
  await box.getByRole("button", { name: "Đếm sóng" }).scrollIntoViewIfNeeded();  // the button under the chart scrolled it away
  await press(26, "top");
  await expect(count).toContainText(/Kênh tạm: nến ngày [\d/]+ cao hơn điểm 3, sóng 3 còn chạy/);
});

test("the final channel is drawn from point 4 and tells the close under the line 2-4 (Bài 11)", async ({ page, context }) => {
  const { box, count, press } = await start(page, context, [100, 120, 112, 150, 140, 141]);
  const drawn = async () => Number(await box.getByTestId("tb-canvas").getAttribute("data-overlay"));
  await box.getByRole("button", { name: "Đếm sóng" }).click();
  await press(0, "bottom");
  await expect(count.getByRole("status")).toContainText("Bấm vào điểm 1");
  const before = await drawn();
  for (const [k, i] of [10, 20, 30, 40].entries()) {
    await press(i, k % 2 ? "bottom" : "top");
    await expect(count.getByRole("status")).toContainText(`Bấm vào điểm ${k + 2}`);
  }
  await expect.poll(drawn).toBe(before + 7);  // four waves, the line 2-4, the middle and the far line
  await expect(count).toContainText(/Kênh cuối, đường 2-4 ở nến mới nhất là 153,50, đổi theo từng phiên\. Đã đóng cửa dưới đường này ngày [\d/]+: bài coi là 5 sóng đã xong; nếu sóng 5 đã có đỉnh thì bấm điểm 5/);
  await expect(count).toContainText("Đường giữa 166,00, biên trên 178,50");
  await expect(count).toContainText("39% đến 43% số lần giá vẫn lập đỉnh mới");
  await expect(count).not.toContainText("Kênh tạm");
  if (process.env.SHOT_COUNT) await box.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-final.png") });
  await page.setViewportSize({ width: 375, height: 900 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await count.getByRole("button", { name: "Xóa cách đếm" }).click();
});

test("wave 2 or 4 of a count is taken to Đếm nhịp chỉnh, which then knows the wave it corrects (Bài 09)", async ({ page, context }) => {
  const { box, count: waves, press } = await start(page, context, [100, 150, 120, 140, 128, 136]);
  const correction = box.getByRole("group", { name: "Nhịp chỉnh của bạn" });
  await box.getByRole("button", { name: "Đếm sóng" }).click();
  await press(0, "bottom");
  await expect(waves.getByRole("status")).toContainText("Bấm vào điểm 1");
  await expect(waves.getByRole("button", { name: /Đếm nhịp chỉnh/ })).toHaveCount(0);  // wave 1 is not over yet
  await press(10, "top");
  await waves.getByRole("button", { name: "Xét sóng 2 trong Đếm nhịp chỉnh" }).click();
  await expect(box.getByRole("button", { name: "Đếm nhịp chỉnh", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect(correction).toContainText("sóng 2 trong Đếm sóng");
  await expect(correction.getByRole("status")).toContainText("Bấm vào điểm A");
  for (const [k, i] of [20, 30, 40].entries()) {
    await press(i, k % 2 ? "top" : "bottom");
    await expect(correction.getByRole("status")).toContainText(`Bấm vào điểm ${["B", "C", "D"][k]}`);
    if (k > 0) continue;
    const five = correction.getByRole("group", { name: "Số sóng con của sóng A" }).getByRole("button", { name: "5 sóng con" });  // Bài 13
    await five.click();
    await expect(correction).toContainText("nên sóng C không chắc sẽ đến");
    await five.click();
    await box.getByRole("button", { name: "Đếm sóng" }).scrollIntoViewIfNeeded();  // the button under the chart scrolled it away
  }
  await press(50, "top");
  await expect(correction).toContainText("khớp tam giác thu hẹp");
  await expect(correction).toContainText("Đây là sóng 2 trong Đếm sóng, mà bài cấm tam giác ở sóng 2");
  await waves.getByRole("button", { name: "Xét sóng 2 trong Đếm nhịp chỉnh" }).click();
  await expect(correction).toContainText("khớp tam giác thu hẹp");  // the same wave: nothing is started again
  await waves.getByRole("button", { name: "Xóa cách đếm" }).click();
  await expect(correction).toContainText("nếu sóng trước là sóng 1 thì cách đếm này sai");
  await correction.getByRole("button", { name: "Xóa cách đếm" }).click();
});

test("waves 2 and 4 are compared by the pattern each was given in Đếm nhịp chỉnh, and each comes back with its button (Bài 13)", async ({ page, context }) => {
  // wave 2 from 10 to 25 is a zigzag in three legs of five candles, wave 4 from 30 to 45 another
  const at = [0, 10, 15, 20, 25, 30, 35, 40, 45, 50], turns = [100, 140, 125, 132, 115, 200, 180, 190, 165, 195];
  const levels = Array.from({ length: 51 }, (_, i) => { const k = Math.max(1, at.findIndex((v) => v >= i)); return turns[k - 1] + ((turns[k] - turns[k - 1]) * (i - at[k - 1])) / (at[k] - at[k - 1]); });
  const { open, box, count: waves, press } = await start(page, context, levels, 1);
  const correction = box.getByRole("group", { name: "Nhịp chỉnh của bạn" }), show = () => box.getByRole("button", { name: "Đếm sóng" }).scrollIntoViewIfNeeded();
  await box.getByRole("button", { name: "Đếm sóng" }).click();
  for (const [k, i] of [0, 10, 25, 30].entries()) {
    await press(i, k % 2 ? "top" : "bottom");
    await expect(waves.getByRole("status")).toContainText(`Bấm vào điểm ${k + 1}`);
  }
  const correct = async (wave: number, points: number[]) => {
    await waves.getByRole("button", { name: `Xét sóng ${wave} trong Đếm nhịp chỉnh` }).click();
    await expect(correction.getByRole("status")).toContainText("Bấm vào điểm A");
    await show();
    for (const [k, i] of points.entries()) {
      await press(i, k % 2 ? "top" : "bottom");
      await expect(correction.getByRole("status")).toContainText(`Bấm vào điểm ${["B", "C", "D"][k]}`);
    }
    await expect(correction).toContainText("khớp zigzag");
  };
  await correct(2, [15, 20, 25]);
  await expect(waves).toContainText("Kết cấu: sóng 2 là zigzag, nên theo bài sóng 4 là flat, tam giác hoặc W-X-Y.");
  await box.getByRole("button", { name: "Đếm sóng" }).click();
  await show();
  await press(45, "bottom");
  await expect(waves).toContainText("Hoán đổi về kết cấu: sóng 2 là zigzag, chưa gọi được tên sóng 4");
  await expect(waves.getByRole("button", { name: "Xét sóng 4 trong Đếm nhịp chỉnh (sóng 2 được giữ lại)" })).toBeVisible();
  await correct(4, [35, 40, 45]);
  await expect(waves).toContainText("Khác bài: Hoán đổi về kết cấu: sóng 2 và sóng 4 đều là zigzag");
  await open();
  await expect(waves).toContainText("sóng 2 và sóng 4 đều là zigzag");  // both kept on this browser
  await waves.getByRole("button", { name: /^Xét sóng 2/ }).click();
  await expect(correction).toContainText("sóng 2 trong Đếm sóng");
  await expect(correction).toContainText("khớp zigzag");  // its points came back
  if (process.env.SHOT_COUNT) await box.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-structure.png") });
  await page.setViewportSize({ width: 375, height: 900 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await waves.getByRole("button", { name: "Xóa cách đếm" }).click();
  await correction.getByRole("button", { name: "Xóa cách đếm" }).click();
});
