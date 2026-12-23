import { Check, CircleHelp, X } from "lucide-react";

type Criterion = { id: string; label: string; passed: boolean | null; detail: string };
type Sign = { id: string; label: string; flag: boolean | null; detail: string; rule?: string };
// kind: Piotroski's F-Score for most tickers; "health" for banks, securities firms and insurers (sector ratios, no level).
// steps: Quy trình điều tra 5 bước (13/12/2026), the ids of each step's signs; step 5 adds up the four before it.
export type Step = { step: number; title: string; question: string; ids: string[]; flagged: number; evaluated: number };
export type Quality = { applicable: boolean; reason: string | null; signs: Sign[]; note?: string | null; fiscal_note?: string | null; steps?: Step[];
  f_score: { kind?: "f_score" | "health"; title?: string; year: string; score: number; evaluated: number; level: "strong" | "medium" | "weak" | null;
    criteria: Criterion[] } | null };

const LEVEL = { strong: { label: "mạnh", tone: "good" }, medium: { label: "trung bình", tone: "" }, weak: { label: "yếu", tone: "bad" } } as const;

/** One line of a ticker's Tổng quan: the score, its level and how many signs are on, or why there is no score; the list itself is on
 * the Thuyết minh & rủi ro tab. */
export function qualitySummary(q: Quality): string {
  const f = q.f_score;
  if (!q.applicable || !f) return q.reason ?? "Chưa có số liệu.";
  const flags = q.signs.filter((s) => s.flag).length;
  return [`${f.kind === "health" ? `${f.title} ${f.year}` : `F-Score năm ${f.year}`}: ${f.score}/${f.evaluated} tiêu chí đánh giá được`,
    ...(f.level ? [`mức ${LEVEL[f.level].label}`] : []), flags > 0 ? `${flags} dấu hiệu cần xem kỹ` : "không dấu hiệu nào cần xem kỹ"].join(" · ");
}

/** Score in a table cell: F-Score or the sector health score over evaluated criteria, the level when there is one, or why there is none. */
export function FScoreCell({ q }: { q: Quality | undefined }) {
  if (!q) return <>—</>;
  if (!q.applicable) return <span className="caption">Không áp dụng</span>;
  const f = q.f_score;
  if (!f) return <span className="caption">Chưa có số liệu</span>;
  const flags = q.signs.filter((s) => s.flag).length;
  return <>
    {f.score}/{f.evaluated}{f.level && <> <span className={`pill ${LEVEL[f.level].tone}`}>{LEVEL[f.level].label}</span></>}
    <div className="caption">{f.kind === "health" ? "sức khỏe ngành" : "F-Score"}</div>
    {flags > 0 && <div className="caption">{flags} dấu hiệu cần xem kỹ</div>}
  </>;
}

/** The signs under their forensic step, in the backend's order; null for a stored result from before the steps. */
export function stepGroups(q: Quality): (Step & { signs: Sign[] })[] | null {
  if (!q.steps) return null;
  const byId = new Map(q.signs.map((s) => [s.id, s]));
  return q.steps.map((s) => ({ ...s, signs: s.ids.flatMap((id) => byId.get(id) ?? []) }));
}

export const stepTally = (s: Step) => s.evaluated === 0 ? "chưa có dấu hiệu nào đánh giá được"
  : `${s.flagged} dấu hiệu bật / ${s.evaluated} đánh giá được`;

/** Thu gọn dấu hiệu tắt (13/12/2026): the signs that are on or could not be read, in the order given, and the ones that are off. */
export function splitSigns(signs: Sign[]): { shown: Sign[]; off: Sign[] } {
  return { shown: signs.filter((s) => s.flag !== false), off: signs.filter((s) => s.flag === false) };
}

const SignItem = ({ s }: { s: Sign }) => <li>{mark(s.flag, false)} <strong>{s.label}</strong>
  {s.flag && <> <span className="pill warn">cần xem kỹ</span></>}
  <span className="caption"> — {s.detail}</span>
  {s.rule && <details className="sign-rule"><summary>Quy tắc</summary><span className="caption">{s.rule}</span></details>}</li>;

/** The signs on or unread in full; the ones that are off behind one "N dấu hiệu tắt" to open. */
function Signs({ signs }: { signs: Sign[] }) {
  const { shown, off } = splitSigns(signs);
  return <>
    {shown.length > 0 && <ul className="quality-list">{shown.map((s) => <SignItem key={s.id} s={s} />)}</ul>}
    {off.length > 0 && <details className="quality-off"><summary>{off.length} dấu hiệu tắt</summary>
      <ul className="quality-list">{off.map((s) => <SignItem key={s.id} s={s} />)}</ul></details>}
  </>;
}

/** Quy trình điều tra 5 bước: each step's title, its question and count, then its signs; step 5 only sums up. */
function StepList({ groups }: { groups: (Step & { signs: Sign[] })[] }) {
  return <ol className="quality-steps">{groups.map((g) => <li key={g.step}>
    <strong>Bước {g.step}. {g.title}</strong> <span className="caption">· {stepTally(g)}</span>
    <div className="caption">{g.question}</div>
    {g.signs.length > 0 && <Signs signs={g.signs} />}
  </li>)}</ol>;
}

const mark = (v: boolean | null, good: boolean) => v === null
  ? <CircleHelp size={14} aria-label="không đánh giá được" className="muted" />
  : v === good ? <Check size={14} aria-label="đạt" className="positive" /> : <X size={14} aria-label="không đạt" className="negative" />;

/** The criteria with their figures, then (F-Score only) the warning signs with their numbers and the app's own rule. */
export function QualityList({ symbol, q, heading = true }: { symbol: string; q: Quality | undefined; heading?: boolean }) {
  if (!q) return null;
  const f = q.f_score;
  const health = f?.kind === "health";
  const groups = stepGroups(q);
  return (
    <section aria-label={`Chất lượng báo cáo ${symbol}`}>
      {heading && <h3>Chất lượng báo cáo</h3>}
      {q.fiscal_note && <p className="notice">{q.fiscal_note}</p>}
      {!f ? <p className="muted">{q.reason}</p> : <>
        <p><strong>{health ? `${f.title} ${f.year}` : `F-Score năm ${f.year}`}: {f.score}/{f.evaluated} tiêu chí đánh giá được</strong>
          {f.level ? <> · <span className={`pill ${LEVEL[f.level].tone}`}>{LEVEL[f.level].label}</span></>
            : <span className="caption"> · cần ít nhất 7/9 số tiêu chí đánh giá được mới xếp mức</span>}</p>
        <ul className="quality-list">{f.criteria.map((c) => <li key={c.id}>{mark(c.passed, true)} <strong>{c.label}</strong>
          <span className="caption"> — {c.detail}</span></li>)}</ul>
        {q.signs.length > 0 && <>
          <h4>{groups ? "Dấu hiệu theo quy trình điều tra 5 bước" : "Dấu hiệu cần xem kỹ"}</h4>
          {q.note && <p className="notice">{q.note}</p>}
          {groups ? <StepList groups={groups} />
            : <Signs signs={q.signs} />}
        </>}
        {health
          ? <p className="caption">F-Score của Piotroski không dùng được cho ngân hàng, chứng khoán, bảo hiểm. Điểm sức khỏe là bộ tiêu chí của ứng dụng từ chỉ số ngành
            VNDirect công bố, so quý gần nhất với cùng quý năm trước. Mức xếp theo quy tắc của ứng dụng, quy đổi mốc Piotroski theo số tiêu chí: mạnh khi trượt
            nhiều nhất 1 tiêu chí, yếu khi đạt không quá 2/9 số tiêu chí. Không phải lời khuyên mua bán.</p>
          : <p className="caption">F-Score (Piotroski): 9 tiêu chí so năm gần nhất với năm trước; 8–9 mạnh, 0–2 yếu. Dấu hiệu là quy tắc của ứng dụng,
            chỉ cho thấy điểm bất thường cần đọc kỹ báo cáo, không kết luận gian lận và không phải lời khuyên mua bán. M-Score (Beneish): 8 chỉ số, trên −1,78 từ 2 trong 5 năm là
            cần xem kỹ. F-Score (Dechow): xác suất sai sót so với mức bình thường, trên 1,85 là cần xem kỹ. Nguồn: báo cáo tài chính năm của VNDirect.</p>}
      </>}
    </section>
  );
}
