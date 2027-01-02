import { describe, expect, it } from "vitest";
import { missingCount, missingLine, missingReason, move, refParts } from "./value-chains";

const reading = { direction: "flat" as const, change: "0", kind: "ratio" as const, from: "2026-08-01", date: "2026-09-01", value: "100", stale: true };

describe("what keeps a chain's factors unread", () => {
  it("says why for each reason", () => {
    expect(missingReason({ missing: { reason: "no_series", max_age_days: null }, reading: null })).toBe("chưa có nguồn số liệu");
    expect(missingReason({ missing: { reason: "stale", max_age_days: 75 }, reading })).toBe("số mới nhất 01/09/2026, quá 75 ngày");
    expect(missingReason({ missing: { reason: "one_point", max_age_days: 75 }, reading: { ...reading, direction: null, stale: false } }))
      .toBe("mới có một kỳ số liệu, chưa so được");
    expect(missingReason({ missing: { reason: "no_data", max_age_days: 75 }, reading: null })).toBe("chưa tải được số liệu");
    expect(missingReason({ missing: null, reading })).toBeNull();
  });
  it("lists the unread factors on the card, the heaviest first, and nothing when all are read", () => {
    const f = (label: string, weight: "major" | "minor" | "small", status: "unknown" | "good", missing: { reason: "no_series"; max_age_days: null } | null) =>
      ({ label, weight, status, missing, reading: null });
    expect(missingLine([f("Nhỏ", "small", "unknown", { reason: "no_series", max_age_days: null }), f("Đọc được", "major", "good", null),
      f("Chính", "major", "unknown", { reason: "no_series", max_age_days: null })]))
      .toBe("Thiếu: Chính (chưa có nguồn số liệu); Nhỏ (chưa có nguồn số liệu)");
    expect(missingLine([f("Đọc được", "major", "good", null)])).toBeNull();
    expect(missingCount([f("Chính", "major", "unknown", { reason: "no_series", max_age_days: null }), f("Đọc được", "major", "good", null)])).toBe(1);
  });
});

describe("a series read against the same days a year before", () => {
  it("says more or less water than a year before, over the week", () => {
    const r = { direction: "up" as const, change: "14.29", kind: "yoy" as const, from: "2026-11-14", date: "2026-11-20", value: "-5", stale: false };
    expect(move(r)).toBe("nhiều hơn cùng kỳ năm trước 14,3% (bình quân 7 ngày)");
    expect(move({ ...r, direction: "down", change: "-12.00" })).toBe("ít hơn cùng kỳ năm trước 12% (bình quân 7 ngày)");
    expect(move({ ...r, direction: "flat", change: "4.00" })).toBe("gần bằng cùng kỳ năm trước (+4%, bình quân 7 ngày)");
  });
});

describe("a month read against the same month a year before", () => {
  it("says higher or lower than a year before, for the month", () => {
    const r = { direction: "up" as const, change: "8.40", kind: "yoy_month" as const, from: "2026-10-31", date: "2026-10-31", value: "8.4", stale: false };
    expect(move(r)).toBe("cao hơn cùng kỳ năm trước 8,4%");
    expect(move({ ...r, direction: "down", change: "-3.00" })).toBe("thấp hơn cùng kỳ năm trước 3%");
    expect(move({ ...r, direction: "flat", change: "1.50" })).toBe("gần bằng cùng kỳ năm trước (+1,5%)");
  });
});

describe("a year-to-date figure read against the same month a year before", () => {
  it("says the year so far is above or below the same month a year before, in points", () => {
    const r = { direction: "down" as const, change: "-1.91", kind: "ytd_yoy" as const, from: "2025-10-31", date: "2026-10-31", value: "13.4", stale: false };
    expect(move(r)).toBe("lũy kế thấp hơn cùng kỳ năm trước 1,91 điểm");
    expect(move({ ...r, direction: "up", change: "1.40" })).toBe("lũy kế cao hơn cùng kỳ năm trước 1,40 điểm");
    expect(move({ ...r, direction: "flat", change: "0.40" })).toBe("lũy kế gần bằng cùng kỳ năm trước (+0,40 điểm)");
  });
  it("says the same month a year before is missing", () => {
    expect(missingReason({ missing: { reason: "no_prior_year", max_age_days: 100 }, reading: { ...reading, direction: null, change: null, stale: false } }))
      .toBe("chưa có số cùng kỳ năm trước");
  });
});

describe("customs imports read three months against the same three a year before", () => {
  it("says the last three months are above or below the same months a year before, with the months", () => {
    const r = { direction: "down" as const, change: "-0.1058", kind: "yoy_3m" as const, from: "2025-09-30", date: "2026-11-30", value: "35673408", stale: false };
    expect(move(r)).toBe("3 tháng đến 11/2026 thấp hơn cùng kỳ năm trước 10,6%");
    expect(move({ ...r, direction: "up", change: "0.1182" })).toBe("3 tháng đến 11/2026 cao hơn cùng kỳ năm trước 11,8%");
    expect(move({ ...r, direction: "flat", change: "0.0130" })).toBe("3 tháng đến 11/2026 gần bằng cùng kỳ năm trước (+1,3%)");
  });
});

describe("a source cited by title only", () => {
  const sources = { acbs: { title: "Ngành Ngân hàng", publisher: "ACBS", date: "2026-06", url: "https://acbs.com.vn/a.pdf" },
    lesson: { title: "Phân tích ngành (buổi 5, mục 7)", publisher: "Khóa MAI", date: "2026-12", url: null } };
  it("links a report and names a course's notes without a link", () => {
    expect(refParts({ source: "acbs", page: 2 }, sources)).toEqual({ text: "ACBS, 06/2026, tr. 2", url: "https://acbs.com.vn/a.pdf" });
    expect(refParts({ source: "lesson", page: null }, sources)).toEqual({ text: "Khóa MAI: Phân tích ngành (buổi 5, mục 7), 12/2026", url: null });
  });
});

describe("a month's comparison whose base is far back", () => {
  it("says the base date and how many days back it is", () => {
    const r = { direction: "down" as const, change: "-0.2843", kind: "ratio" as const, from: "2026-10-22", date: "2026-12-17", value: "18044", stale: false,
      span_days: 56, long_span: true };
    expect(move(r)).toBe("giảm 28,4% (so với 22/10/2026, cách 56 ngày: không có số gần mốc 1 tháng hơn)");
    expect(move({ ...r, change: "-0.0920", from: "2026-11-12", span_days: 35, long_span: false })).toBe("giảm 9,2%");
    expect(move({ ...r, change: "-0.0920", from: "2026-04-01", span_days: 91, long_span: false, quarterly: true }))
      .toBe("giảm 9,2% (số theo quý: so với quý trước, 01/04/2026)");
  });
});
