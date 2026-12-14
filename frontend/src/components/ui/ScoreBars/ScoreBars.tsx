import { cn } from '@/lib/cn';
import { STATES } from '@/lib/states';
import type { State } from '@/types/desk';

/** 0 to 1 for each state. Null = not known yet. */
export type Scores = Record<State, number | null>;

/** The five states. The two rule scores are strengths, not probabilities: the rule fires at the mark. */
export function ScoreBars({ scores, active }: { scores: Scores; active?: State }) {
  return (
    <dl className="flex flex-col gap-1.5">
      {(Object.keys(STATES) as State[]).map((state) => {
        const { label, source, colour } = STATES[state];
        const score = scores[state];
        return (
          <div key={state} className="flex items-center gap-2 text-xs">
            <dt className={cn('w-28 flex-none', state === active ? 'font-bold' : 'text-muted')}>
              {label}
              {source === 'rule' && <span className="text-2xs font-normal text-muted"> · rule</span>}
            </dt>
            <dd className="relative h-2.5 flex-1 overflow-hidden rounded-full bg-track">
              <span
                className="block h-full rounded-full transition-[width] duration-500 motion-reduce:transition-none"
                style={{ width: `${(score ?? 0) * 100}%`, backgroundColor: colour }}
              />
              {source === 'rule' && <span className="absolute inset-y-0 left-1/2 w-px bg-ink" />}
            </dd>
            <dd className="w-10 text-right font-mono">{score?.toFixed(2) ?? '–'}</dd>
          </div>
        );
      })}
    </dl>
  );
}
