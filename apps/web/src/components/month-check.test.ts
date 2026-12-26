import { expect, it } from "vitest";
import { leadText } from "./month-check";

const c = (id: string, status: "todo" | "ok", ticked = false) => ({ id, name: id, href: "/", status, text: "", key: "", ticked });

it("counts only what still needs a look", () => {
  const v = { month: "2026-12", closed_on: null };
  expect(leadText({ ...v, checks: [c("a", "todo", true), c("b", "todo"), c("d", "ok")] })).toBe("Tháng 12/2026: còn 1/2 việc cần xem.");
  expect(leadText({ ...v, checks: [c("a", "todo", true)] })).toBe("Tháng 12/2026: đã xem hết 1 việc.");
  expect(leadText({ ...v, checks: [c("d", "ok")] })).toBe("Tháng 12/2026: không có việc nào cần xem.");
  expect(leadText({ ...v, closed_on: "2026-12-26", checks: [c("b", "todo")] })).toBe("Lượt tháng 12/2026 đã xong ngày 26/12/2026, còn 1 việc chưa xem.");
});
