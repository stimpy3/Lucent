import { Card } from '@/components/ui/Card/Card';
import { LineChart } from '@/components/ui/LineChart/LineChart';
import { STATES } from '@/lib/states';
import type { DevRecord } from '@/lib/dev/types';

/** Charts are at least this long, so a young call doesn't stretch across the whole width. */
const MIN_SECONDS = 30;

const percent = (value: number) => `${Math.round(value * 100)}%`;
/** The model's three. Stressed and resigned are rule strengths, so they stay as bars only. */
const MODEL_STATES = [
  ['Calm', 'calm'],
  ['Angry', 'angry'],
  ['Distressed', 'distressed'],
] as const;

interface VoiceChartProps {
  records?: DevRecord[];
  /** The call locked without a record saying so: the button, or a failure. */
  locked?: boolean;
  /** Why there is no graph. Shown when there are no records. */
  note?: string;
}

/** Energy, mood and the model's three scores, over the seconds Ava listened. */
export function VoiceChart({ records = [], locked, note }: VoiceChartProps) {
  const last = records.at(-1);
  const from = records[0]?.t ?? 1;
  const shared = {
    from,
    seconds: Math.max(from + MIN_SECONDS - 1, last?.t ?? 0),
    shadeFrom: records.find((r) => r.latched)?.t ?? (locked ? last?.t : null),
  };
  const series = (value: (record: DevRecord) => number | null | undefined) =>
    records.map((r) => ({ t: r.t, value: r.speech ? (value(r) ?? null) : null }));

  return (
    <Card icon="activity" title="Voice over time" subtitle="Gaps are silence · shading is the lock">
      {last ? (
        <>
          <LineChart
            label="Energy (−1 to 1)"
            points={series((r) => r.arousal)}
            min={-1}
            max={1}
            {...shared}
          />
          <LineChart label="Mood (−1 to 1)" points={series((r) => r.valence)} min={-1} max={1} {...shared} />
          {MODEL_STATES.map(([label, state]) => (
            <LineChart
              key={state}
              label={label}
              points={series((r) => r.scores?.[state])}
              min={0}
              max={1}
              height={26}
              format={percent}
              colour={STATES[state].colour}
              {...shared}
            />
          ))}
          <p className="text-2xs text-muted">
            Time is seconds listened: nothing is analysed while Ava speaks.
          </p>
        </>
      ) : (
        <p className="text-xs text-muted">{note ?? 'Nothing heard yet.'}</p>
      )}
    </Card>
  );
}
