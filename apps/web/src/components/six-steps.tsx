"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";
import { RulesOfTicker } from "./clear-rules";
import { FLAT_RECORD, flatText } from "./flat-board";
import { saveJournal } from "./journal-view";
import { CAVEAT, DIP_RECORD, FRAMES, isDip, levelsText, NO_VERDICT, placeText, signsRecord, signsText, type Steps, STRATEGIES, waitText, wayText } from "./six-steps-text";

const dmy = (iso: string) => iso.split("-").reverse().join("/");

function Choice({ symbol, steps }: { symbol: string; steps: Steps }) {
  const [frame, setFrame] = useState("");
  const [strategy, setStrategy] = useState("");
  const [why, setWhy] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const wait = waitText(steps, strategy);
  async function save() {
    if (!frame || !strategy) { setMessage("Chọn khung thời gian và chiến lược trước khi lưu."); return; }
    setBusy(true);
    try {
      await saveJournal({ symbol, kind: "view", reason: why.trim(), emotion: null, emotion_note: "", steps: { frame, strategy } });
      setMessage("Đã lưu nhận định vào Nhật ký."); setWhy(""); setStrategy("");
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); } finally { setBusy(false); }
  }
  return (
    <>
      <div className="formgrid">
        <label className="field">Khung thời gian<select value={frame} onChange={(e) => setFrame(e.target.value)}><option value="">Chưa chọn</option>{FRAMES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label className="field">Chiến lược<select value={strategy} onChange={(e) => setStrategy(e.target.value)}><option value="">Chưa chọn</option>{STRATEGIES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label className="field">Vì sao<input value={why} maxLength={4000} onChange={(e) => setWhy(e.target.value)} placeholder="Không bắt buộc" /></label>
      </div>
      {wait && <p className="caption" role="status">{wait}</p>}
      <div className="actions"><button type="button" className="btn" disabled={busy} onClick={() => void save()}>Lưu nhận định vào Nhật ký</button></div>
      {message && <p className="caption" role="status">{message}</p>}
    </>
  );
}

export type StepsRead = { symbol: string; steps?: Steps | null; error?: string } | null;
/** The steps of a ticker; null while they are read, or when there is no ticker yet. */
export function useSteps(symbol: string | null): StepsRead {
  const [got, setGot] = useState<StepsRead>(null);
  useEffect(() => {
    if (!symbol) return;
    let alive = true;
    api<{ steps: Steps | null }>(`trend/steps/${encodeURIComponent(symbol)}`).then((d) => { if (alive) setGot({ symbol, steps: d.steps }); },
      (e) => { if (alive) setGot({ symbol, error: e instanceof ApiError ? e.failure.message : "Chưa đọc được giá." }); });
    return () => { alive = false; };
  }, [symbol]);
  return got?.symbol === symbol ? got : null;
}

/** Sáu bước trước khi mua (DHE Bài 09, 27/12/2026): three steps read from the prices, two chosen by the owner. Never a verdict.
 * `brief`: in Kiểm tra trước khi mua, whose first part already told the signs, the rules and a flat ticker. */
export function StepsCard({ symbol, now, brief = false }: { symbol: string; now: StepsRead; brief?: boolean }) {
  const d = now?.steps;
  return (
    <div role="group" aria-label={`Sáu bước của ${symbol}`}>
      <strong>Sáu bước trước khi mua: {symbol}</strong>
      {!now && <p className="caption fx-loading" role="status">Đang đọc giá…</p>}
      {now?.error && <p className="caption">{now.error}</p>}
      {now && !now.error && !d && <p className="caption">Kho giá dài hạn chưa có {symbol} nên chưa điền được các bước.</p>}
      {d && <>
        <ol>
          <li><strong>Kháng cự, hỗ trợ.</strong> {levelsText(d)}</li>
          <li><strong>Chiều xu hướng.</strong> {wayText(d)}{d.flat && !(brief && d.flat.flat) && <> {flatText(d.flat)}{d.flat.flat && <span className="caption"> {FLAT_RECORD}</span>}</>}</li>
          <li><strong>Vị thế xu hướng.</strong> {placeText(d)}{isDip(d) && <span className="caption"> {DIP_RECORD}</span>}</li>
        </ol>
        {brief ? <p className="caption">Dấu hiệu xấu và quy tắc của mã nằm ở Dấu hiệu đã đo phía trên.</p> : <>
          <p><strong>{signsText(d)}</strong></p>
          <p className="caption">{signsRecord(d)} {CAVEAT}</p>
          <RulesOfTicker symbol={symbol} />
        </>}
        <p><strong>4 và 5. Khung thời gian, chiến lược.</strong> Bạn chọn.</p>
        <p className="caption">{NO_VERDICT}</p>
        <Choice key={symbol} symbol={symbol} steps={d} />
        <p><strong>6. Công thức giao dịch.</strong> {brief ? "Mức dừng lỗ, khối lượng và mốc lời nằm ở Lệnh này phía trên." : "Mức dừng lỗ, khối lượng và mốc lời nằm trong Kiểm tra trước khi mua ở form ghi lệnh mua."}</p>
        <p className="caption">Tính theo giá đóng cửa {dmy(d.on)} là {formatDecimal(String(d.close), 2)} (nghìn đồng, đã điều chỉnh), khung tuần chỉ tính tuần đã xong. Không phải khuyến nghị.</p>
      </>}
    </div>
  );
}

const SixSteps = ({ symbol }: { symbol: string }) => <StepsCard symbol={symbol} now={useSteps(symbol)} />;

/** The same steps for any HOSE ticker, on Xu hướng. */
export function SixStepsSection() {
  const [typed, setTyped] = useState("");
  const [symbol, setSymbol] = useState<string | null>(null);
  const clean = typed.trim().toUpperCase(), ready = /^[A-Z0-9]{3,10}$/.test(clean);
  return (
    <section className="surface" aria-label="Sáu bước trước khi mua">
      <h2>Sáu bước trước khi mua</h2>
      <p className="caption">Đi theo thứ tự của bài: kháng cự và hỗ trợ, chiều, vị thế, khung thời gian, chiến lược, rồi mới tới công thức. Tra được mọi mã HOSE có trong kho giá dài hạn.</p>
      <form className="actions" onSubmit={(e) => { e.preventDefault(); if (ready) setSymbol(clean); }}>
        <label className="field">Mã cần xem<input value={typed} maxLength={10} onChange={(e) => setTyped(e.target.value)} placeholder="FPT" autoCapitalize="characters" /></label>
        <button type="submit" className="btn primary" disabled={!ready}>Xem</button>
      </form>
      {symbol && <SixSteps symbol={symbol} />}
    </section>
  );
}
