/** The spec files of one part of the browser tests (owner, 25/12/2026). Longest first, each to the part with the least time so far; a file not
 * measured yet counts as the median, so a new one is run without touching durations.json. onboarding.spec.ts runs first in every part (it
 * starts each part's empty store) and is not shared out.
 * @param {string[]} files @param {Record<string, number>} seconds @param {string} lane "2/3" @returns {string[]} */
export function laneFiles(files, seconds, lane) {
  const m = /^([1-9])\/([1-9])$/.exec(lane);
  if (!m || Number(m[1]) > Number(m[2])) throw new Error(`E2E_LANE không hợp lệ: ${lane}`);
  const rest = files.filter((f) => f !== "onboarding.spec.ts").sort();
  const known = rest.map((f) => seconds[f]).filter((s) => s !== undefined).sort((a, b) => a - b);
  const median = known[Math.floor(known.length / 2)] ?? 1;
  const time = (f) => seconds[f] ?? median;
  const lanes = Array.from({ length: Number(m[2]) }, () => ({ total: 0, files: [] }));
  for (const f of [...rest].sort((a, b) => time(b) - time(a) || a.localeCompare(b))) {
    const least = lanes.reduce((x, y) => (y.total < x.total ? y : x));
    least.files.push(f);
    least.total += time(f);
  }
  return lanes[Number(m[1]) - 1].files.sort();
}
