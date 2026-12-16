import { ActionLadder } from '@/components/Talk/ActionLadder';
import { CallFlow, type Flow } from '@/components/Talk/CallFlow';
import { Card, CardBody, CardHeader } from '@/components/Talk/Card';
import type { DevRecord } from '@/lib/dev/types';
import { cn } from '@/lib/cn';
import { STATES } from '@/lib/states';

/** The model's three outputs, in order, with their colours. Stressed and resigned are rules, not scores. */
const OUTPUTS = [
  { name: 'calm', ...STATES.calm },
  { name: 'angry', ...STATES.angry },
  { name: 'distressed', ...STATES.distressed },
];
const W = 300;
const H = 90;

/** What the models say while the call goes on, second by second. */
export function TalkPanel({
  records,
  flow,
  now,
  running,
  pressure,
  onPressure,
  handed,
}: {
  records: DevRecord[];
  flow: Flow | null;
  now: string;
  running: boolean;
  pressure: boolean;
  onPressure: (on: boolean) => void;
  /** Why the call went to a person, or null while Ava has it. */
  handed: string | null;
}) {
  const latest = records.at(-1);
  // The first 2 spoken seconds cannot lock or open pressure (the backend marks them), and are not shown.
  const heard = records.findLast((r) => r.speech && r.reading && !r.warming);
  const scores = heard?.trace?.p_scaled ?? heard?.p;
  const allowed = records.findLast((r) => r.allowed)?.allowed;
  // The one state shown on top: crying first, then a rule (stressed, resigned), then the model's.
  // Crying comes from the sound tagger, not from the three scores, so it moves none of the lines.
  // A spoken second carries the flag in its reading; a silent one on the record.
  const cried = (r: DevRecord) => (r.reading?.red_flag ?? r.red_flag) === 'crying';
  const crying = records.slice(-5).some(cried);
  const state = heard?.brief?.state ?? heard?.reading?.state;
  const own = OUTPUTS.findIndex((o) => o.name === state);
  const top = crying
    ? { label: 'Crying', colour: OUTPUTS[2].colour, ink: OUTPUTS[2].ink, score: null }
    : state
      ? {
          label: STATES[state].label,
          colour: STATES[state].colour,
          ink: STATES[state].ink,
          score: own < 0 ? null : (scores?.[own] ?? null),
        }
      : null;
  // The states that are not scores: two rules on the voice, one count from the words, one sound detector.
  // A rule has no strength until it has learnt this speaker's normal.
  const rule = (name: 'stressed' | 'resigned') =>
    state === name ? 'yes' : heard?.scores?.[name] == null ? 'needs more speech' : 'no';
  const dodges = flow?.unanswered ?? 0;
  const others: [string, string, string][] = [
    ['Stressed', 'voice rule', rule('stressed')],
    ['Resigned', 'voice rule', rule('resigned')],
    ['Evasive', 'from words', dodges >= 3 ? 'yes' : `no (${dodges} of 3 dodges)`],
    ['Crying', 'sound detector', crying ? 'yes' : 'no'],
  ];
  // One line per output over the whole call; a silent second leaves a gap.
  const seconds = records.at(-1)?.t ?? 1;
  const at = (t: number) => 3 + ((t - 1) / Math.max(seconds - 1, 1)) * (W - 6);
  const line = (k: number) => {
    let path = '';
    let drawing = false;
    for (const r of records) {
      const v = r.speech && !r.warming ? (r.trace?.p_scaled ?? r.p)?.[k] : undefined;
      const x = at(r.t);
      if (v !== undefined)
        path += `${drawing ? 'L' : 'M'}${x.toFixed(1)} ${(H - 3 - v * (H - 6)).toFixed(1)}h0`;
      drawing = v !== undefined;
    }
    return path;
  };

  return (
    <aside
      aria-label="What the models say"
      className="flex min-h-0 min-w-0 flex-col gap-3 overflow-y-auto [scrollbar-width:none]"
    >
      <CallFlow flow={flow} now={now} />

      <div className="grid grid-cols-2 items-start gap-3">
        <Card>
          {/* The circle takes the colour of the state. */}
          <CardHeader
            icon="voice"
            title="How you sound"
            subtitle="From the voice only, never the words"
            iconClass={top ? 'text-surface' : undefined}
            iconStyle={top ? { backgroundColor: top.colour } : undefined}
            pulse={top?.label}
          />
          <CardBody>
            <p className={cn('text-2xl font-bold', !top && 'text-muted')} style={{ color: top?.ink }}>
              {top ? top.label : 'Nothing heard yet'}
              {top?.score != null && (
                <span className="ml-2 font-mono text-base">{Math.round(top.score * 100)}%</span>
              )}
            </p>
            <ul className="flex flex-col gap-1.5">
              {OUTPUTS.map((o, i) => (
                <li key={o.name} className="text-xs font-semibold">
                  <div className="flex justify-between">
                    <span className="capitalize" style={{ color: o.ink }}>
                      {o.name}
                      {o.name === 'calm' && ' (cooperative)'}
                    </span>
                    <span className="font-mono">{scores ? `${Math.round(scores[i] * 100)}%` : '–'}</span>
                  </div>
                  <div className="mt-0.5 h-1.5 overflow-hidden rounded-full bg-track">
                    <div
                      className="h-full rounded-full transition-[width] duration-500 motion-reduce:transition-none"
                      style={{ width: `${(scores?.[i] ?? 0) * 100}%`, backgroundColor: o.colour }}
                    />
                  </div>
                </li>
              ))}
            </ul>
            <ul className="flex flex-col gap-1 border-t border-line pt-2" aria-label="Other states">
              {others.map(([name, from, value]) => (
                <li key={name} className="flex justify-between gap-2 text-xs font-semibold">
                  <span>
                    {name} <span className="font-normal text-muted">· {from}</span>
                  </span>
                  <span
                    className={
                      value === 'yes'
                        ? 'rounded-sm bg-distressed-soft px-1.5 font-bold text-distressed-ink'
                        : 'text-muted'
                    }
                  >
                    {value}
                  </span>
                </li>
              ))}
            </ul>
            {records.some(cried) && (
              <p className="text-2xs font-semibold" style={{ color: OUTPUTS[2].ink }}>
                ┆ Crying heard: a separate sound detector, so the lines do not move.
              </p>
            )}
            <svg
              viewBox={`0 0 ${W} ${H}`}
              className="w-full rounded-md bg-surface-soft"
              role="img"
              aria-label="Calm, angry and distressed over the call, with the seconds crying was heard"
            >
              {records.filter(cried).map((r) => (
                <line
                  key={r.t}
                  x1={at(r.t)}
                  x2={at(r.t)}
                  y1={0}
                  y2={H}
                  stroke={OUTPUTS[2].colour}
                  strokeWidth={2}
                  strokeDasharray="4 3"
                />
              ))}
              {OUTPUTS.map((o, k) => (
                <path
                  key={o.name}
                  d={line(k)}
                  fill="none"
                  stroke={o.colour}
                  strokeWidth={2}
                  strokeLinecap="round"
                />
              ))}
            </svg>
          </CardBody>
        </Card>

        <ActionLadder
          current={latest?.action ?? null}
          allowed={allowed}
          calmRun={latest?.trace?.latch.calm_run ?? 0}
          lockedBy={latest?.latched ? (latest.reason ?? 'a person takes over') : handed}
          distressHeard={records.some((r) => r.trace?.latch.distress_heard)}
          noticed={records.some((r) => r.notice)}
          running={running}
          pressure={pressure}
          onPressure={onPressure}
        />
      </div>
    </aside>
  );
}
