import { ApiError } from "./api";

const TRIES = 3, PAUSE_MS = 3000;

/** Reads a board that may still be worked out. The proxy gives up after 15 seconds (502) while the app goes on and keeps what it finds, so the
 * same question a little later is answered quickly (31/12/2026). Only for reads. live: false once the page is left. */
export async function patient<T>(ask: () => Promise<T>, live: () => boolean): Promise<T> {
  for (let n = 1; ; n++) {
    try {
      return await ask();
    } catch (e) {
      if (n === TRIES || !(e instanceof ApiError) || e.failure.status !== 502) throw e;
      await new Promise((done) => setTimeout(done, PAUSE_MS));
      if (!live()) throw e;
    }
  }
}
