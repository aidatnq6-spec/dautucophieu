"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { chartHref } from "../lib/chart-pick";
import { formatDecimal } from "../lib/format";

/** plan: the stop kept with the newest buy of this holding; stop_on: the first close under it; followed: whether the stored closes can tell. */
export type ExitRow = { symbol: string; since: string; plan: { on: string; stop: string; stop_on: string | null; followed: boolean } | null; conditions: number; alerts: string[]; ready: boolean };
const dmy = (iso: string) => iso.slice(0, 10).split("-").reverse().join("/");
const num = (v: string) => formatDecimal(v, 2);

export const planText = ({ plan }: Pick<ExitRow, "plan">): string => (!plan ? "Chưa lưu"
  : `${num(plan.stop)}, lưu ngày ${dmy(plan.on)}${plan.stop_on ? `; đã đóng cửa dưới mức này ngày ${dmy(plan.stop_on)}` : plan.followed ? "" : "; chưa theo dõi được vì thiếu giá lúc ghi"}`);
export const conditionText = ({ conditions }: Pick<ExitRow, "conditions">) => (conditions ? `${conditions} điều kiện` : "Chưa có");
export const alertText = ({ alerts }: Pick<ExitRow, "alerts">) => (alerts.length ? alerts.map(num).join("; ") : "Chưa đặt");
export function headText(rows: ExitRow[]): string {
  const missing = rows.filter((r) => !r.ready).length;
  return missing === 0 ? `Cả ${rows.length} mã đang nắm đều đã có ít nhất một cách xử lý.` : `${missing} trong ${rows.length} mã đang nắm chưa có cách nào.`;
}

/** Cách xử lý khi sai (Elliott, Bài 21, 30/12/2026): what is already in place for each ticker held should the price go the wrong way. Computed on this machine only. */
export function ExitPlans() {
  const [rows, setRows] = useState<ExitRow[] | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<{ rows: ExitRow[] }>("journal/exits").then((v) => { if (live) setRows(v.rows); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  if (message) return <p className="errors" role="alert">Cách xử lý khi sai: {message}</p>;
  if (!rows || rows.length === 0) return null;
  return (
    <section className="surface" aria-label="Cách xử lý khi sai">
      <h2>Cách xử lý khi sai</h2>
      <p>{headText(rows)}</p>
      <p className="caption">Mỗi mã nên có sẵn ít nhất một cách trước khi giá đi ngược ý: mức dừng lỗ lưu cùng lệnh mua, điều kiện của Luận điểm đầu tư, hoặc cảnh báo giá phía dưới.</p>
      <table className="fv-table" aria-label="Cách xử lý của từng mã đang nắm">
        <thead><tr><th>Mã</th><th>Dừng lỗ lúc mua</th><th>Điều kiện của luận điểm</th><th>Cảnh báo giá phía dưới</th><th>Tình trạng</th></tr></thead>
        <tbody>{rows.map((r) => <tr key={r.symbol}>
          <td><strong>{r.symbol}</strong><div className="caption">nắm từ {dmy(r.since)}</div></td>
          <td data-label="Dừng lỗ lúc mua">{planText(r)}</td><td data-label="Điều kiện của luận điểm">{conditionText(r)}</td><td data-label="Cảnh báo giá phía dưới">{alertText(r)}</td>
          <td data-label="Tình trạng">{r.ready ? "Đã có" : <><strong>Chưa có</strong>: <Link href="/portfolio#ke-hoach">đặt điều kiện</Link> hoặc <Link href={chartHref(r.symbol)}>đặt cảnh báo giá</Link></>}</td>
        </tr>)}</tbody>
      </table>
      <p className="caption">Chỉ tính mức dừng lỗ lưu từ lần nắm hiện tại, luận điểm đang mở và cảnh báo chưa báo. Mức dừng lỗ tính bằng nghìn đồng, đã đổi theo cổ tức và phát hành. Phần mềm không đoán mức nào hợp với bạn, không gửi Telegram và không gửi danh sách này cho AI.</p>
    </section>
  );
}
