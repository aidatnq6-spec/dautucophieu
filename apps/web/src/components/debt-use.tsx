import { formatRatio, formatVnd } from "../lib/format";

export type DebtUseView = { debt: Record<"live" | "consume" | "invest" | "unset", string>; unset: string[]; no_balance: string[]; consumables: string; consumables_missing: string[]; consumer_assets: string | null;
  consumer_ratio: string | null; invest_assets: string | null; invest_ratio: string | null; net_worth_with: string | null; payment: string; income: string | null; payment_ratio: string | null; over: boolean | null; debt_ceiling: string;
  income_from: { source: "cashflow" | "wealth_check"; months: string[] } | null };

function against(v: DebtUseView, debt: string, ratio: string | null, assets: string | null, of: string, none: string): string {
  if (debt === "0") return "không có";
  if (ratio !== null) return `${formatVnd(debt)} · bằng ${formatRatio(ratio, 1)} ${of} (${formatVnd(assets)})`;
  if (v.unset.length || v.no_balance.length) return `${formatVnd(debt)} · chưa tính tỷ lệ: còn khoản vay chưa chọn mục đích hoặc chưa có dư nợ`;
  return `${formatVnd(debt)} · ${assets === "0" ? none : "chưa tính tỷ lệ: tài sản tương ứng còn thiếu giá trị"}`;
}

/** What the debt paid for, one line each: [what, reading]. */
export function debtLines(v: DebtUseView): [string, string][] {
  const own = (BigInt(v.debt.live) + BigInt(v.debt.consume)).toString();
  return [
    ["Nợ cho nhà để ở và tiêu dùng", against(v, own, v.consumer_ratio, v.consumer_assets, "nhà để ở và tài sản tiêu dùng", "không có nhà để ở hay tài sản tiêu dùng nào trong sổ")],
    ["Nợ cho đầu tư", against(v, v.debt.invest, v.invest_ratio, v.invest_assets, "tài sản đầu tư", "không có tài sản đầu tư nào trong sổ")],
    ["Trả nợ tháng này so với thu nhập", v.payment_ratio !== null ? `${formatVnd(v.payment)} · ${formatRatio(v.payment_ratio, 1)} thu nhập (${formatVnd(v.income)})`
      : `${formatVnd(v.payment)} · chưa so được: ${v.income === null ? "chưa có thu nhập ở Thu chi hằng tháng hay Sức khỏe tài chính" : "có khoản vay thiếu lãi hoặc số tháng còn lại, hoặc thu nhập bằng 0"}`],
  ];
}

const my = (m: string) => `${m.slice(5, 7)}/${m.slice(0, 4)}`;

/** Nợ tiêu dùng và nợ đầu tư (26/12/2026): shown once there is a loan or a consumer asset in the book. */
export function DebtUse({ view: v }: { view: DebtUseView }) {
  return (
    <section aria-label="Nợ tiêu dùng và nợ đầu tư">
      <h3>Nợ tiêu dùng và nợ đầu tư</h3>
      <dl className="ln-flow">
        {debtLines(v).map(([name, text]) => <div key={name}><dt>{name}</dt><dd>{text}</dd></div>)}
        {v.consumables !== "0" && <div><dt>Tài sản ròng kể cả tài sản tiêu dùng</dt><dd>{v.net_worth_with === null ? "Chưa đủ số" : formatVnd(v.net_worth_with)}</dd></div>}
      </dl>
      {v.over && <p className="notice pv-note" data-testid="du-over">Trả nợ chiếm {formatRatio(v.payment_ratio, 1)} thu nhập, vượt ngưỡng {v.debt_ceiling.replace(".", ",")}% bạn đặt.</p>}
      {v.unset.length > 0 && <p className="notice pv-note" data-testid="du-unset">Chưa chọn mục đích: {v.unset.join(", ")}. Bấm Sửa ở khoản vay để chọn.</p>}
      {v.consumables_missing.length > 0 && <p className="notice pv-note">Tài sản tiêu dùng chưa có giá trị: {v.consumables_missing.join(", ")}.</p>}
      <p className="caption">Tài sản tiêu dùng không cộng vào Tài sản ròng ở trên. {v.income_from && (v.income_from.source === "cashflow" ? `Thu nhập là trung bình các tháng ${v.income_from.months.map(my).join(", ")} ở Thu chi hằng tháng.` : "Thu nhập lấy từ Sức khỏe tài chính.")} So sánh, không phải khuyến nghị.</p>
    </section>
  );
}
