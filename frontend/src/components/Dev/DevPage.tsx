'use client';

import { useRef, useState } from 'react';
import { VoiceChart } from '@/components/Chats/VoiceChart';
import { Button } from '@/components/ui/Button/Button';
import { ScoreBars } from '@/components/ui/ScoreBars/ScoreBars';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';
import type { DevEngine, DevRecord } from '@/lib/dev/types';
import { useDevSession } from '@/lib/dev/use-dev-session';
import { LATENCY_BUDGET_MS, summarise } from '@/lib/latency';
import { ACTIONS } from '@/types/desk';
import { Bars, Heatmap, LoudnessBars, Spectrum, Waveform } from './plots';
import { Stage } from './Stage';

const OUTPUTS = ['calm', 'angry', 'distressed'];
const named = (values: number[]): [string, number][] => values.map((v, i) => [OUTPUTS[i], v]);
const signed = (v: number) => `${v >= 0 ? '+' : ''}${v.toFixed(2)}`;

const Empty = ({ children }: { children: string }) => <p className="text-xs text-muted">{children}</p>;

/** One bar per second of the run; pick one to inspect it. */
function Timeline({
  records,
  shown,
  onPick,
}: {
  records: DevRecord[];
  shown?: DevRecord;
  onPick: (t: number) => void;
}) {
  return (
    <div className="flex min-w-0 gap-0.5 overflow-x-auto p-0.5" aria-label="Seconds of this run">
      {records.map((r) => (
        <button
          key={r.t}
          type="button"
          onClick={() => onPick(r.t)}
          title={`${r.t} s · ${r.speech ? r.reading?.state : 'silent'}${r.latched ? ' · locked' : ''}`}
          aria-label={`Second ${r.t}`}
          className={cn(
            'h-7 w-3 flex-none rounded-sm',
            !r.speech && 'bg-track',
            r.reading?.state === 'calm' && 'bg-calm',
            r.reading?.state === 'angry' && 'bg-accent-strong',
            r.reading?.state === 'distressed' && 'bg-alert',
            r.latched && 'border-b-4 border-ink',
            r === shown && 'ring-2 ring-ink',
          )}
        />
      ))}
    </div>
  );
}

/** Every stage from the voice check to the action, for one second. */
function Stages({
  record,
  previous,
  engine,
}: {
  record?: DevRecord;
  previous?: DevRecord;
  engine: DevEngine | null;
}) {
  const trace = record?.trace;
  const noGru = engine && !engine.gru ? 'This engine has no GRU of ours, so this stage is not used.' : null;
  const waiting =
    record && !record.speech
      ? record.red_flag
        ? `No speech. ${record.red_flag} noted, not locked.`
        : `Skipped: ${record.skipped ?? 'no speech in this second'}.`
      : 'Waiting for speech.';
  const memory = trace?.memory;
  const before = previous?.trace.memory;

  return (
    <>
      <Stage
        id="vad"
        step={4}
        note={trace && `${trace.voiced_s} s voiced · threshold ${trace.threshold_db} dB`}
      >
        {record && trace ? (
          <>
            <LoudnessBars db={trace.frames_db} voiced={trace.voiced} threshold={trace.threshold_db} />
            <p className="flex flex-wrap items-center gap-1.5 text-xs">
              <Tag tone={record.speech ? 'accent' : 'neutral'}>{record.speech ? 'speech' : 'skipped'}</Tag>
              {record.skipped && <Tag>{record.skipped}</Tag>}
              {trace.pause && <Tag>pause: turn ends</Tag>}
              <span className="font-mono text-muted">
                level {trace.level_db} dB · peak {trace.peak}
              </span>
              {trace.peak >= 0.99 && <Tag tone="alert">clipping</Tag>}
            </p>
          </>
        ) : (
          <Empty>No audio processed yet.</Empty>
        )}
      </Stage>

      <Stage id="tagger" step={5} note={engine && !engine.tagger && 'off (no weights in backend/models/)'}>
        {record?.tags ? (
          <Bars
            values={Object.entries(record.tags).filter(
              (e): e is [string, number] => typeof e[1] === 'number',
            )}
          />
        ) : (
          <Empty>No scores.</Empty>
        )}
      </Stage>

      <Stage
        id="encoder"
        step={6}
        className="col-span-2"
        note={
          trace?.features && `${engine?.encoder} · ${trace.features.length} steps × 3 × ${trace.feature_dim}`
        }
      >
        {trace?.features ? (
          <div className="grid grid-cols-3 gap-2">
            {[0, 1, 2].map((layer) => (
              <Heatmap
                key={layer}
                label={`Layer ${layer + 1} of 3`}
                columns={trace.features!.map((step) => step[layer])}
                height={96}
              />
            ))}
          </div>
        ) : (
          <Empty>{waiting}</Empty>
        )}
      </Stage>

      <Stage id="mix" step={7}>
        {trace?.layer_weights ? (
          <Bars values={trace.layer_weights.map((v, i) => [`Layer ${i + 1}`, v])} />
        ) : (
          <Empty>{noGru ?? waiting}</Empty>
        )}
      </Stage>

      <Stage id="projection" step={8}>
        {trace?.projection ? (
          <Heatmap label="10 steps × 128 numbers" columns={trace.projection} />
        ) : (
          <Empty>{noGru ?? waiting}</Empty>
        )}
      </Stage>

      <Stage id="memory" step={9} className="col-span-2">
        {memory ? (
          <>
            {memory.map((layer, i) => (
              <Heatmap key={i} label={`Memory layer ${i + 1}`} columns={layer.map((v) => [v])} height={28} />
            ))}
            {before && (
              <Heatmap
                label="Change since the last spoken second (top layer)"
                columns={memory.at(-1)!.map((v, i) => [v - before.at(-1)![i]])}
                height={28}
              />
            )}
          </>
        ) : (
          <Empty>{noGru ?? waiting}</Empty>
        )}
      </Stage>

      <Stage id="outputs" step={10}>
        {record?.p ? (
          <>
            <Bars values={named(record.p)} />
            <p className="font-mono text-xs text-muted">
              {record.arousal == null || record.valence == null
                ? 'This engine gives no arousal or valence.'
                : `arousal ${signed(record.arousal)} · valence ${signed(record.valence)}`}
            </p>
            {trace?.logits && (
              <p className="font-mono text-2xs text-muted">
                raw scores {trace.logits.map(signed).join('  ')}
              </p>
            )}
            {trace?.labels && (
              <>
                <p className="pt-1 text-xs font-bold">All nine labels, before grouping into three</p>
                <Bars values={Object.entries(trace.labels)} />
              </>
            )}
          </>
        ) : (
          <Empty>{waiting}</Empty>
        )}
      </Stage>

      <Stage id="scaling" step={11} note={trace?.m !== undefined && `m = ${trace.m}`}>
        {trace?.p_scaled ? <Bars values={named(trace.p_scaled)} /> : <Empty>{waiting}</Empty>}
      </Stage>

      <Stage id="reading" step={12}>
        {record?.reading ? (
          <p className="flex flex-wrap items-center gap-2 text-xs">
            <StateTag state={record.reading.state} confidence={record.reading.confidence} />
            <Tag tone={record.reading.audio_ok ? 'neutral' : 'alert'}>
              audio {record.reading.audio_ok ? 'ok' : `poor: ${record.reading.audio_problem}`}
            </Tag>
            <Tag tone={record.reading.red_flag ? 'alert' : 'neutral'}>
              red flag: {record.reading.red_flag ?? 'none'}
            </Tag>
            {record.reading.confidence < 0.5 && <Tag tone="alert">under 50%: counts as unsure</Tag>}
          </p>
        ) : (
          <Empty>{waiting}</Empty>
        )}
      </Stage>

      <Stage id="brief" step={13}>
        {record?.brief && record.scores ? (
          <>
            <ScoreBars scores={record.scores} active={record.brief.state} />
            <p className="flex flex-wrap items-center gap-2 text-xs">
              <StateTag state={record.brief.state} />
              <span className="text-muted">{record.brief.why}</span>
            </p>
          </>
        ) : (
          <Empty>{waiting}</Empty>
        )}
      </Stage>

      <Stage id="ladder" step={14} note={record?.ladder && `level ${record.ladder.level} of 2`}>
        {record?.ladder ? (
          <p className="text-xs">
            Proposes <strong>{record.ladder.proposed ?? 'nothing'}</strong>
            <span className="block text-muted">{record.ladder.why}</span>
          </p>
        ) : (
          <Empty>{waiting}</Empty>
        )}
      </Stage>

      <Stage id="latch" step={15}>
        {trace ? (
          <div className="flex flex-col gap-1.5 text-xs">
            <p className="flex flex-wrap items-center gap-1.5">
              <Tag tone={trace.latch.latched ? 'alert' : 'accent'}>
                {trace.latch.latched ? 'LOCKED' : 'open'}
              </Tag>
              Last readings:
              {trace.latch.recent_bad.length === 0 && <span className="text-muted">none yet</span>}
              {trace.latch.recent_bad.map((bad, i) => (
                <Tag key={i} tone={bad ? 'alert' : 'neutral'}>
                  {bad ? 'bad' : 'ok'}
                </Tag>
              ))}
            </p>
            <p>Calm, confident in a row: {Math.min(5, trace.latch.calm_run)} of 5 needed for pressure</p>
            {trace.latch.distress_heard && <p>Distress heard: no pressure for the rest of this call.</p>}
            <p className="text-muted">{record?.reason ?? trace.latch.reason}</p>
          </div>
        ) : (
          <Empty>Not stepped yet.</Empty>
        )}
      </Stage>

      <Stage id="action" step={16}>
        {record?.tone && (
          <p className="text-xs">
            Tone: <strong>{record.tone.tone}</strong> · speed {record.tone.speed}
          </p>
        )}
        <ul className="flex flex-col gap-1 text-xs">
          {ACTIONS.map((action) => (
            <li
              key={action}
              className={cn(
                'rounded-md border border-line px-2 py-1 font-semibold first-letter:uppercase',
                record?.action === action && 'border-ink bg-ink text-surface',
                record?.allowed && !record.allowed.includes(action) && 'text-muted line-through',
              )}
            >
              {action}
            </li>
          ))}
        </ul>
      </Stage>
    </>
  );
}

export function DevPage() {
  const { running, engine, records, error, backlog, wave, start, stop } = useDevSession();
  const [pushy, setPushy] = useState(false);
  const [vulnerable, setVulnerable] = useState(false);
  const [picked, setPicked] = useState<number | null>(null);
  const [take, setTake] = useState<string | null>(null);
  const chooser = useRef<HTMLInputElement>(null);

  const index = picked === null ? records.length - 1 : records.findIndex((r) => r.t === picked);
  const record: DevRecord | undefined = records[index];
  const previous = records.slice(0, Math.max(0, index)).findLast((r) => r.trace.memory);
  const turns = records.slice(0, index + 1).flatMap((r) => (r.turn ? [r.turn] : []));
  const times = summarise(records.flatMap((r) => (r.speech && r.ms !== undefined ? [r.ms] : [])));

  return (
    <div className="h-full overflow-auto">
      <div className="mx-auto flex max-w-350 flex-col gap-3 pb-6">
        <div className="flex flex-wrap items-center gap-3 rounded-card border border-line bg-surface p-3">
          <div className="leading-tight">
            <h1 className="text-lg font-extrabold">Dev: inside the pipeline</h1>
            <p className="text-2xs text-muted">
              Your microphone or a recorded take, one update per second. Nothing is saved.
            </p>
          </div>
          <Button
            onClick={() => {
              setPicked(null);
              setTake(null);
              if (running) stop();
              else void start({ pushy, vulnerable });
            }}
          >
            {running ? 'Stop' : 'Start microphone'}
          </Button>
          <Button variant="outline" disabled={running} onClick={() => chooser.current?.click()}>
            Play a take
          </Button>
          <input
            ref={chooser}
            type="file"
            accept="audio/*"
            className="hidden"
            onChange={(event) => {
              const file = event.target.files?.[0];
              event.target.value = ''; // so the same take can be chosen again
              if (!file) return;
              setPicked(null);
              setTake(file.name);
              void start({ pushy, vulnerable }, false, file);
            }}
          />
          <span className="text-2xs text-muted">{take ?? 'Team recordings only'}</span>
          <label className="flex items-center gap-1.5 text-xs">
            <input
              type="checkbox"
              checked={pushy}
              disabled={running}
              onChange={(event) => setPushy(event.target.checked)}
            />
            Bot keeps asking to push for payment
          </label>
          <label className="flex items-center gap-1.5 text-xs">
            <input
              type="checkbox"
              checked={vulnerable}
              disabled={running}
              onChange={(event) => setVulnerable(event.target.checked)}
            />
            Vulnerable borrower
          </label>
          <span className="ml-auto font-mono text-2xs text-muted">
            {engine ? `${engine.engine} · ${engine.device} · m = ${engine.m}` : 'no backend session'}
          </span>
          {backlog >= 1 && <Tag tone="alert">{backlog.toFixed(1)} s behind</Tag>}
        </div>

        {error && (
          <p
            role="alert"
            className="rounded-card bg-alert-soft px-3 py-2 text-xs font-semibold text-alert-ink"
          >
            {error}
          </p>
        )}

        {records.length > 0 && (
          <div className="flex items-center gap-2 rounded-card border border-line bg-surface p-2">
            <Timeline records={records} shown={record} onPick={setPicked} />
            <span className="ml-auto flex-none font-mono text-xs">second {record?.t}</span>
            {picked !== null && (
              <Button size="sm" variant="outline" onClick={() => setPicked(null)}>
                Follow live
              </Button>
            )}
          </div>
        )}

        {records.length > 0 && <VoiceChart records={records} />}

        <div className="grid grid-cols-2 items-start gap-3">
          <Stage id="mic" step={1} className="col-span-2" note={running ? 'live · last 5 s' : 'stopped'}>
            <Waveform samples={wave} />
          </Stage>
          <Stage id="phone" step={2} note="off by default">
            {record?.trace.spectrum_in && record.trace.spectrum_model ? (
              <>
                <Spectrum label="Recorded" db={record.trace.spectrum_in} />
                <Spectrum label="Model hears" db={record.trace.spectrum_model} />
              </>
            ) : (
              <Empty>Waiting for speech.</Empty>
            )}
          </Stage>
          <Stage id="window" step={3} note={record && `window ${record.trace.window_s} s`}>
            <div className="flex h-5 gap-0.5" aria-hidden>
              <span className="flex-1 rounded-sm bg-accent-soft" />
              <span className="flex-1 rounded-sm bg-accent-soft" />
              <span className="flex-1 rounded-sm bg-accent-strong" />
            </div>
            <Empty>Two older seconds for context; the newest one (dark) is scored.</Empty>
          </Stage>

          <Stages record={record} previous={previous} engine={engine} />

          <Stage id="turn" step={17}>
            <p className="flex flex-wrap items-center gap-1 text-xs">
              This turn so far:
              {record?.trace.turn_so_far.length ? (
                record.trace.turn_so_far.map((state, i) => <StateTag key={i} state={state} />)
              ) : (
                <span className="text-muted">nothing</span>
              )}
            </p>
            {turns.slice(-4).map((turn) => (
              <p key={turn.end} className="flex items-center gap-2 text-xs">
                <span className="font-mono text-muted">
                  {turn.start}–{turn.end} s
                </span>
                <StateTag state={turn.state} confidence={turn.confidence} />
              </p>
            ))}
          </Stage>

          <Stage id="timing" step={18} note={`target < ${LATENCY_BUDGET_MS} ms`}>
            <p className="font-mono text-xs">
              this second: total {record?.ms ?? '–'} ms · encoder {record?.trace.ms?.encoder ?? '–'} ms ·
              network {record?.trace.ms?.network ?? '–'} ms
            </p>
            {times && (
              <p className={cn('font-mono text-xs', times.median > LATENCY_BUDGET_MS && 'text-warn')}>
                run: median {times.median} ms · 95th {times.p95} ms
              </p>
            )}
          </Stage>
        </div>
      </div>
    </div>
  );
}
