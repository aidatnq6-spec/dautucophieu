import { describe, expect, it } from "vitest";
import { readForecast, resultText, ruleText, type Forecast, type Form } from "./forecast-book";

const form: Form = { who: "Podcast", text: "Fed tăng", metric: "M:fed_effr", symbol: "", kind: "at", made_on: "2026-12-20", due: "2027-12-31", low: "4,5", high: "", level: "", direction: "up", window_from: "", window_to: "" };
const today = "2026-12-26";
const f = (over: object): Forecast => ({ id: "a", entered_on: today, who: "P", text: "t", metric: "VNINDEX", kind: "at", made_on: "2026-12-20", due: "2027-12-31", low: "1800", high: null, level: null, direction: null, window_from: null,
  window_to: null, metric_name: { label: "VN-Index", unit: "điểm" }, result: { status: "waiting", leaning: false, reason: null, decided_by: { date: "2026-12-25", value: "1573.14" }, latest: { date: "2026-12-25", value: "1573.14" } }, ...over });

describe("forecast book", () => {
  it("reads only the fields of the chosen kind", () => {
    expect(readForecast(form, today)).toEqual({ ok: expect.objectContaining({ low: "4.5", high: null, level: null, window_from: null }) });
    expect(readForecast({ ...form, kind: "touch", level: "-1,5", direction: "down" }, today)).toEqual({ ok: expect.objectContaining({ level: "-1.5", direction: "down", low: null }) });
    expect(readForecast({ ...form, metric: "S", symbol: " fpt " }, today)).toEqual({ ok: expect.objectContaining({ metric: "S:FPT" }) });
  });
  it("reads 4.5 as four and a half and 1.800 as eighteen hundred", () => {
    expect(readForecast({ ...form, low: "4.5", high: "1.800" }, today)).toEqual({ ok: expect.objectContaining({ low: "4.5", high: "1800" }) });
  });
  it("says what is wrong with an entry", () => {
    const bad = (over: Partial<Form>) => (readForecast({ ...form, ...over }, today) as { error: string }).error;
    expect(bad({ who: " " })).toContain("người dự báo");
    expect(bad({ due: today })).toContain("sau hôm nay");
    expect(bad({ low: "" })).toContain("ít nhất một mức");
    expect(bad({ low: "5", high: "4" })).toContain("nhỏ hơn");
    expect(bad({ kind: "bottom", window_from: "2027-01-01", window_to: "2028-06-30" })).toContain("nằm giữa");
    expect(bad({ metric: "S", symbol: "" })).toContain("mã HOSE");
  });
  it("puts the rule in words", () => {
    expect(ruleText(f({}))).toBe("VN-Index vào ngày 31/12/2027 từ 1.800 điểm trở lên");
    expect(ruleText(f({ kind: "bottom", window_from: "2027-01-01", window_to: "2027-06-30" }))).toBe("VN-Index có mức thấp nhất (tính đến 31/12/2027) rơi vào 01/01/2027–30/06/2027");
    expect(ruleText(f({ metric_name: { label: "Lãi suất", unit: "%/năm" }, low: "4.5", high: "5" }))).toBe("Lãi suất vào ngày 31/12/2027 từ 4,5%/năm đến 5%/năm");
  });
  it("says where things stand or what settled it", () => {
    expect(resultText(f({}))).toBe("Mới nhất: 1.573,14 điểm (25/12/2026), đang nằm ngoài mức dự báo.");
    expect(resultText(f({ kind: "touch", result: { status: "wrong", leaning: false, reason: null, decided_by: null, latest: null } }))).toBe("Không lần nào chạm mức này.");
    expect(resultText(f({ result: { status: "unknown", leaning: null, reason: "gap_at_due", decided_by: null, latest: null } }))).toContain("45 ngày trước ngày chấm");
  });
});
