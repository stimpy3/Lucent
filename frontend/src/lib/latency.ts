/** The brief's budget for one update, in milliseconds. */
export const LATENCY_BUDGET_MS = 500;

/** Nearest-rank percentile of a sorted list. */
const percentile = (sorted: number[], p: number) => sorted[Math.ceil((p / 100) * sorted.length) - 1];

export function summarise(times: number[]) {
  if (times.length === 0) return null;
  const sorted = [...times].sort((a, b) => a - b);
  return { last: times[times.length - 1], median: percentile(sorted, 50), p95: percentile(sorted, 95) };
}
