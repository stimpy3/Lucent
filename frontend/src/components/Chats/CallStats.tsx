import { Card } from '@/components/ui/Card/Card';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { cn } from '@/lib/cn';
import type { DevRecord } from '@/lib/dev/types';
import { LATENCY_BUDGET_MS, summarise } from '@/lib/latency';

/** Shown once raised. None of them locks the call by itself, except crying. */
const FLAGS = {
  crying: 'Crying',
  sudden_calm: 'Sudden calm after anger',
  no_response: 'No reply after Ava spoke',
};

/** In seconds listened, like the graph. */
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

/** Red flags, one row for each thing said, and how long an update takes. */
export function CallStats({ records }: { records: DevRecord[] }) {
  const flags = Object.entries(FLAGS).flatMap(([flag, label]) => {
    const first = records.find((r) => (r.reading?.red_flag ?? r.red_flag) === flag);
    return first ? [{ label, at: first.t }] : [];
  });
  const turns = records.flatMap((r) => (r.turn ? [r.turn] : []));
  const times = summarise(records.flatMap((r) => (r.speech && r.ms !== undefined ? [r.ms] : [])));

  return (
    <Card icon="clock" title="Turns and timing" subtitle="One state for each thing said">
      {flags.length > 0 && (
        <ul aria-label="Red flags" className="flex flex-col gap-1">
          {flags.map(({ label, at }) => (
            <li
              key={label}
              className="rounded-control bg-alert-soft px-2 py-1 text-xs font-semibold text-alert-ink"
            >
              {label} · {clock(at)}
            </li>
          ))}
        </ul>
      )}
      {turns.length > 0 ? (
        <ol className="flex flex-col gap-1.5">
          {turns.map((turn) => (
            <li key={turn.start} className="flex items-center gap-2 text-xs">
              <span className="w-20 flex-none font-mono text-muted">
                {clock(turn.start)}–{clock(turn.end)}
              </span>
              <StateTag state={turn.state} confidence={turn.confidence} />
            </li>
          ))}
        </ol>
      ) : (
        <p className="text-xs text-muted">No finished turn yet.</p>
      )}
      {times ? (
        <dl className="flex gap-4 border-t border-line-soft pt-2">
          {(
            [
              ['Last', times.last],
              ['Median', times.median],
              ['95th', times.p95],
            ] as const
          ).map(([label, ms]) => (
            <div key={label}>
              <dt className="text-2xs text-muted">{label}</dt>
              <dd className={cn('font-mono text-sm font-bold', ms > LATENCY_BUDGET_MS && 'text-warn')}>
                {ms} ms
              </dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="text-xs text-muted">No update timed yet.</p>
      )}
      <p className="text-2xs text-muted">Update time, against a target under {LATENCY_BUDGET_MS} ms.</p>
    </Card>
  );
}
