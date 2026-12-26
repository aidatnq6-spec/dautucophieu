"use client";

export type ApiFailure = { status: number; code: string; message: string; fields: string[] };
export class ApiError extends Error {
  constructor(public readonly failure: ApiFailure) { super(failure.message); }
}

let csrf: Promise<string> | null = null;
async function csrfToken(): Promise<string> {
  csrf ??= fetch("/api/session", { cache: "no-store", credentials: "same-origin" })
    .then(async (r) => { if (!r.ok) throw new Error(); return (await r.json()).csrfToken as string; })
    .catch((e) => { csrf = null; throw e; });
  return csrf;
}

function clearCsrf() {
  csrf = null;
}

async function request(path: string, method: "GET" | "POST" | "PUT", body: unknown, retryCsrf: boolean): Promise<Response> {
  const headers: Record<string, string> = {};
  if (method !== "GET") {
    headers["content-type"] = "application/json";
    headers["x-csrf-token"] = await csrfToken();
  }
  const response = await fetch(`/api/internal/${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store", credentials: "same-origin" });
  if (retryCsrf && method !== "GET" && response.status === 403) {
    const failure = await response.clone().json().catch(() => ({}));
    if (failure.code === "invalid_csrf") {
      clearCsrf();
      return request(path, method, body, false);
    }
  }
  return response;
}

async function send<T>(path: string, method: "GET" | "POST" | "PUT", body: unknown): Promise<T> {
  let response: Response;
  try {
    response = await request(path, method, body, true);
  } catch {
    throw new ApiError({ status: 0, code: "network", message: "Không kết nối được ứng dụng.", fields: [] });
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new ApiError({ status: response.status, code: data.code ?? "error", message: data.message ?? "Có lỗi xảy ra.", fields: data.fields ?? [] });
  }
  return data as T;
}

type Save = { request_id: string; expected_version?: number; commit?: boolean };
// Saves whose answer was lost: they may or may not be recorded. In this page's memory only.
const unsure = new Map<string, { body: Save; at: number }>();
const UNSURE_MS = 30 * 60_000;

function saveOf(path: string, method: string, body: unknown): Save | null {
  if (method === "GET" || !body || typeof body !== "object" || !("request_id" in body)) return null;
  const save = body as Save;
  return path.endsWith("/read-pdf") || (/\/import/.test(path) && !save.commit) ? null : save;  // reading a PDF and previewing a file save nothing
}

/** Calls the Python business API through the authenticated Next proxy.
 *
 * Pressing save again after an unknown outcome sends the first request again, unchanged: the server recognises its request_id and
 * answers with what it recorded, so nothing is recorded twice. "The same save" is the same content; its version may have been reloaded. */
export async function api<T>(path: string, init: { method?: "GET" | "POST" | "PUT"; body?: unknown } = {}): Promise<T> {
  const method = init.method ?? "GET", save = saveOf(path, method, init.body);
  if (!save) return send<T>(path, method, init.body);
  const key = `${method} ${path} ${JSON.stringify({ ...save, request_id: 0, expected_version: 0 })}`;
  const before = unsure.get(key);
  let body = before && Date.now() - before.at < UNSURE_MS ? before.body : save;
  for (;;) {
    try {
      const data = await send<T>(path, method, body);
      unsure.delete(key);
      return data;
    } catch (e) {
      if (!(e instanceof ApiError)) throw e;
      const { status, code, message } = e.failure;
      if (code === "version_conflict" && body.expected_version !== save.expected_version) {  // the first one never landed, and now cannot
        unsure.delete(key);
        body = save;
        continue;
      }
      if (status !== 0 && status < 500) throw e;
      unsure.set(key, { body, at: Date.now() });
      throw new ApiError({ ...e.failure, message: `Chưa rõ đã lưu hay chưa: ${message} Giữ nguyên nội dung và bấm lưu lại, sẽ không ghi trùng.` });
    }
  }
}

export function requestId(): string {
  return crypto.randomUUID().replaceAll("-", "");
}
