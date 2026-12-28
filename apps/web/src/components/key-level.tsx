"use client";
import { useState } from "react";
import { BellPlus } from "lucide-react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal } from "../lib/format";
import { type Channels, fmtT } from "./bar-channels";
import { Short } from "./chart-notes";

const num = (v: string) => formatDecimal(v, 2);

/** Where the last close is against the newest confirmed low, in the lesson's two cases after a rising channel is left. */
export function keyText(d: Channels): string | null {
  const s = d.status, key = s?.key;
  if (!s || !key) return null;
  const head = `Key Level (đáy đã xác nhận gần nhất): ${num(key.price)}, nến ${fmtT(key.date)}.`;
  if (key.under) return `${head} Giá đóng cửa ${num(s.close)} đã dưới mức này: bài gọi là đảo chiều.`;
  if (s.state === "below") return `${head} Giá đã ra khỏi kênh nhưng đóng cửa ${num(s.close)} còn trên mức này: bài gọi là chuyển xu hướng, đi ngang rồi tăng tiếp.`;
  return `${head} Giá đóng cửa ${num(s.close)} còn trên mức này.`;
}

// Measured 27/12/2026 on today's VN100 since 2016, weekly channels, point 0 in five years (spec 2026-12-27-key-level-design.md); a fixed record.
export const KEY_RECORD = "Đã đo 865 lần các mã VN100 ra khỏi kênh tuần mà còn trên Key Level (từ 2016): 35% lên đỉnh mới trước, 57% đóng cửa dưới Key Level trước, 8% sau một năm chưa rõ. "
  + "Mua sau khi giá thủng Key Level, hoặc khi còn trên mức này, đều không thấy hơn kém ngày thường rõ rệt sau 20 và 60 phiên.";

/** Key Level (DHE Bài 05, 27/12/2026): the level that tells a turn from a pause once a channel is left, and an alert at it. brief: the record is told elsewhere (keyMeasured). */
export const keyMeasured = (d: Channels) => d.frame === "W" && !!d.status?.key && (d.status.state === "below" || d.status.key.under);
export function KeyLevel({ data, brief = false }: { data: Channels; brief?: boolean }) {
  const [note, setNote] = useState<{ key: string; text: string; bad: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const text = keyText(data), key = data.status?.key;
  if (!text || !key) return null;
  const id = `${data.symbol}-${key.price}`;
  async function alertAt(price: string) {
    setBusy(true);
    try {
      const { version } = await api<{ version: number }>("trend/alerts");
      await api("trend/alerts", { method: "PUT", body: { action: "add", symbol: data.symbol, op: "below", price, expected_version: version, request_id: requestId() } });
      setNote({ key: id, text: `Đã đặt cảnh báo ${data.symbol} ≤ ${num(price)}.`, bad: false });
      window.dispatchEvent(new Event("price-alerts"));
    } catch (e) {
      setNote({ key: id, text: e instanceof ApiError ? e.failure.message : "Lỗi lưu cảnh báo.", bad: true });
    }
    setBusy(false);
  }
  return (
    <div role="group" aria-label="Key Level">
      <p>{text}{" "}
        {!key.under && data.basis === "ohlc" && <button type="button" className="btn" disabled={busy} aria-label={`Đặt cảnh báo ${data.symbol} dưới Key Level ${num(key.price)}`}
          onClick={() => void alertAt(Number(key.price).toFixed(2))}><BellPlus size={15} aria-hidden="true" />Đặt cảnh báo</button>}</p>
      {note?.key === id && <p className={note.bad ? "errors" : "notice"} role={note.bad ? "alert" : "status"}>{note.text}</p>}
      {keyMeasured(data) && (brief ? <Short text="mua khi còn trên hay sau khi thủng mức này đều không khác thường rõ" /> : <p className="caption">{KEY_RECORD}</p>)}
    </div>
  );
}
