import { expect, it } from "vitest";
import { type View, pastText, splitText, standText } from "./fall-watch";

const account = { date: "2026-12-25", peak: "2026-11-02", change: "-0.1000", index: "-0.0800", market_part: "-0.0600", own_part: "-0.0400", beta: "0.75", hit: false, room: "0.0500", sessions: 60 };
const view: View = { version: 0, limit: "15", account, index: { since: "2001-08-01", count: 16, judged: 15, higher: 10, median: "0.0470", worst: "-0.2180", rows: [] } };

it("says how far the account is under its peak and from the limit", () => {
  expect(standText(view)).toBe("Cả danh mục đang thấp hơn đỉnh ngày 02/11/2026 10,0%; còn 5,0 điểm phần trăm nữa mới tới ngưỡng 15%.");
  expect(standText({ ...view, limit: "7.5", account: { ...account, hit: true } })).toContain("đã qua ngưỡng 7,5%");
  expect(standText({ ...view, account: { ...account, change: "0.0000" } })).toContain("mức cao nhất");
});

it("splits the fall only when beta is known, and counts the past", () => {
  expect(splitText(account)).toContain("thị trường giải thích −6,0%; phần còn lại −4,0%");
  expect(splitText({ ...account, market_part: null, own_part: null, beta: null })).toContain("chưa tách được");
  expect(pastText(view)).toContain("15 lần có đủ 120 phiên sau đó: cao hơn ở 10 lần");
  expect(pastText({ ...view, index: { ...view.index, judged: 0 } })).toContain("chưa có lần giảm nào");
});
