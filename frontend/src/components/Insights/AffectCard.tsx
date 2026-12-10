import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { LineChart } from '@/components/ui/LineChart/LineChart';
import type { DeskCall, SpeechRecord } from '@/types/desk';

/** Charts are at least this long, so a young call doesn't stretch across the whole width. */
const MIN_SECONDS = 30;

const percent = (value: number) => `${Math.round(value * 100)}%`;
const MODEL_OUTPUTS = ['Calm', 'Angry', 'Distressed'];

/** Arousal, valence and the model's three outputs, second by second. */
export function AffectCard({ call }: { call: DeskCall }) {
  const seconds = Math.max(MIN_SECONDS, call.records.at(-1)?.t ?? 0);
  const series = (value: (record: SpeechRecord) => number | null) =>
    call.records.map((r) => ({ t: r.t, value: r.speech ? value(r) : null }));
  const shared = { seconds, shadeFrom: call.latchedAt };
  const heard = call.records.findLast((r) => r.speech);

  return (
    <Card>
      <CardHeader icon="activity" title="Affect" subtitle="Gaps are silence · shading is the latch" />
      <CardBody>
        {heard && heard.arousal === null ? (
          <p className="text-xs text-muted">This engine gives no arousal or valence.</p>
        ) : (
          <>
            <LineChart
              label="Arousal (−1 to 1)"
              points={series((r) => r.arousal)}
              min={-1}
              max={1}
              {...shared}
            />
            <LineChart
              label="Valence (−1 to 1)"
              points={series((r) => r.valence)}
              min={-1}
              max={1}
              {...shared}
            />
          </>
        )}
        <p className="pt-1 text-2xs text-muted">Model output, before the distress scaling</p>
        {MODEL_OUTPUTS.map((label, i) => (
          <LineChart
            key={label}
            label={label}
            points={series((r) => r.p[i])}
            min={0}
            max={1}
            height={26}
            format={percent}
            {...shared}
          />
        ))}
      </CardBody>
    </Card>
  );
}
