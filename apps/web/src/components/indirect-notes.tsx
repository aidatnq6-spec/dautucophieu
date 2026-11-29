"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";

type Topic = "commitments" | "related";
type Section = { topic: Topic; heading: string; pages: number[]; text: string; truncated: boolean };
type Doc = { id: string; tieu_de: string; ngay: string | null; source: string | null; pages: number | null; sections: Section[]; missing: Topic[] };
type View = { symbol: string; documents: Doc[] };

export const TOPIC: Record<Topic, string> = { commitments: "Cam kết, nợ tiềm tàng và ngoại bảng", related: "Giao dịch với bên liên quan" };

export const pagesText = (pages: number[]) => pages.length > 1 ? `trang ${pages[0]}–${pages[pages.length - 1]}` : `trang ${pages[0]}`;

export function missingText(missing: Topic[]): string | null {
  return missing.length ? `Không thấy mục ${missing.map((t) => TOPIC[t]).join(", ")} trong báo cáo này (báo cáo quý thường lược mục này).` : null;
}

const day = (iso: string | null) => (iso ? iso.split("-").reverse().join("/") : "không rõ ngày");

/** Thuyết minh gián tiếp: the notes on commitments, contingencies and related parties found by their headings in the stored statements. */
export function IndirectNotes({ symbol }: { symbol: string }) {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<View>(`indirect-notes/${symbol}`).then(setView, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [symbol]);
  return (
    <section className="surface" aria-label="Thuyết minh gián tiếp">
      <h2>Thuyết minh gián tiếp</h2>
      <p className="caption">Các mục cam kết, nợ tiềm tàng, ngoại bảng và giao dịch với bên liên quan, tìm theo tiêu đề mục trong báo cáo tài chính đã đọc trên
        máy (Văn bản công bố). Văn bản giữ nguyên như đã đọc, có thể còn lỗi nhận dạng chữ; không trích số, không gửi cho AI. Đối chiếu bản gốc trước khi dùng số.</p>
      {error && <p className="muted">{error}</p>}
      {view && !view.documents.length && <p className="muted">Chưa có báo cáo tài chính nào của {symbol} trong kho; lượt 20:00 sẽ đọc.</p>}
      {view?.documents.map((d) => (
        <div key={d.id} data-testid="indirect-doc">
          <h3>{d.tieu_de} <span className="caption">· {day(d.ngay)}{d.pages ? ` · ${d.pages} trang` : ""}
            {d.source && <> · <a href={d.source} target="_blank" rel="noreferrer">bản gốc</a></>}</span></h3>
          {d.sections.map((s, i) => (
            <details key={i}>
              <summary><strong>{TOPIC[s.topic]}</strong> — {s.heading} <span className="caption">({pagesText(s.pages)})</span></summary>
              <pre className="filing-text">{s.text}</pre>
              {s.truncated && <p className="caption">Mục dài, chỉ hiện phần đầu; đọc tiếp trong bản gốc.</p>}
            </details>
          ))}
          {missingText(d.missing) && <p className="caption">{missingText(d.missing)}</p>}
        </div>
      ))}
    </section>
  );
}
