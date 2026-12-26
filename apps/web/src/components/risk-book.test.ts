import { expect, it } from "vitest";
import { type Risk, lookText, moveText, readForm } from "./risk-book";

const form = { id: "", name: " Tỷ giá ", symbol: "", likely: false, heavy: true, action: "", light: "", review_on: "" };

it("reads the form, a blank ticker being a risk to all", () => {
  expect(readForm(form)).toEqual({ name: "Tỷ giá", symbol: null, likely: false, heavy: true, action: "", light: null, review_on: null });
  expect(readForm({ ...form, symbol: "hpg" })).toMatchObject({ symbol: "HPG" });
  expect(readForm({ ...form, name: " " })).toEqual({ error: "Ghi tên rủi ro." });
  expect(readForm({ ...form, symbol: "h-g" })).toHaveProperty("error");
});

it("says why a risk should be looked at and where it stood", () => {
  expect(lookText({ kind: "light", name: "Giá dầu WTI", before: null, now: "red" })).toBe("đèn Giá dầu WTI đổi từ chưa có số sang nguy hiểm");
  expect(lookText({ kind: "day", day: "2027-01-15" })).toBe("đến ngày xem lại 15/01/2027");
  const risk = { marks: [{ on: "2026-12-01", cell: "transfer" }, { on: "2026-12-26", cell: "avoid" }] } as Risk;
  expect(moveText(risk)).toBe("Chuyển từ ô Chuyển giao sang ô Tránh ngày 26/12/2026.");
  expect(moveText({ ...risk, marks: risk.marks.slice(1) })).toBeNull();
});
