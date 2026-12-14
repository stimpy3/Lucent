'use client';

import { type ReactNode, useEffect, useRef, useState } from 'react';
import { VoiceChart } from '@/components/Chats/VoiceChart';
import { Button } from '@/components/ui/Button/Button';
import { ScoreBars, type Scores } from '@/components/ui/ScoreBars/ScoreBars';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';
import type { DevEngine, DevRecord } from '@/lib/dev/types';
import { useDevSession } from '@/lib/dev/use-dev-session';
import { LATENCY_BUDGET_MS, summarise } from '@/lib/latency';
import { STATES } from '@/lib/states';
import { ACTIONS } from '@/types/desk';
import { Bars, Heatmap, LoudnessBars, Spectrum, Waveform } from './plots';
import { Stage } from './Stage';

const OUTPUTS = ['calm', 'angry', 'distressed'];
const HAND_OFF = 'hand off to a human';
const NO_SCORES: Scores = { calm: null, stressed: null, angry: null, distressed: null, resigned: null };
const named = (values: number[]): [string, number][] => values.map((v, i) => [OUTPUTS[i], v]);
const signed = (v: number) => `${v >= 0 ? '+' : ''}${v.toFixed(2)}`;

const Empty = ({ children }: { children: ReactNode }) => (
  <p className="grid h-full place-items-center px-3 text-center text-xs text-muted">{children}</p>
);

/** One bar per second of the run; click one, or use the arrow keys, to inspect it. */
function Timeline({
  records,
  shown,
  following,
  onPick,
}: {
  records: DevRecord[];
  shown?: DevRecord;
  following: boolean;
  onPick: (t: number | null) => void;
}) {
  const strip = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (following && strip.current) strip.current.scrollLeft = strip.current.scrollWidth;
  }, [records, following]);

  const step = (e: React.KeyboardEvent) => {
    const by = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
    if (!by || !shown) return;
    e.preventDefault();
    const next = records[records.indexOf(shown) + by];
    if (!next) return;
    onPick(next.t);
    strip.current?.querySelector<HTMLElement>(`[data-t="${next.t}"]`)?.focus();
  };

  return (
    <div className="flex h-13 flex-none items-center gap-3 rounded-card bg-surface px-3">
      <div
        ref={strip}
        onKeyDown={step}
        className="flex h-full min-w-0 flex-1 items-center gap-0.5 overflow-x-auto px-0.5 [scrollbar-width:none]"
        aria-label="Seconds of this run"
      >
        {records.length === 0 && (
          <span className="text-xs text-muted">Each second of the run appears here.</span>
        )}
        {records.map((r) => (
          <button
            key={r.t}
            type="button"
            data-t={r.t}
            onClick={() => onPick(r.t)}
            title={`${r.t} s · ${r.speech ? r.reading?.state : 'silent'}${r.latched ? ' · locked' : ''}`}
            aria-label={`Second ${r.t}`}
            aria-pressed={r === shown}
            style={r.speech && r.reading ? { backgroundColor: STATES[r.reading.state].colour } : undefined}
            className={cn(
              'h-7 w-3 flex-none rounded-sm bg-track',
              r.latched && 'border-b-4 border-ink',
              r === shown && 'ring-2 ring-ink',
            )}
          />
        ))}
      </div>
      <span className="w-20 flex-none text-right font-mono text-xs">second {shown?.t ?? '–'}</span>
      <Button
        size="sm"
        variant="outline"
        className={cn(following && 'invisible')}
        onClick={() => onPick(null)}
      >
        Follow live
      </Button>
    </div>
  );
}

/** One of the four phases, scrolling by itself. */
function Column({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return (
    <section aria-label={title} className="flex min-h-0 min-w-0 flex-col gap-2">
      <header className="flex h-5 flex-none items-baseline justify-between gap-2 px-1">
        <h2 className="text-sm font-extrabold">{title}</h2>
        <span className="truncate font-mono text-2xs text-muted">{note}</span>
      </header>
      <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto [scrollbar-width:none]">
        {children}
      </div>
    </section>
  );
}

/** What this second came to: the one thing to read while talking. */
function Now({ record, heard }: { record?: DevRecord; heard?: DevRecord }) {
  const locked = record?.latched;
  const state = heard?.brief?.state;
  return (
    <div
      className={cn(
        'flex h-28 flex-none flex-col justify-between rounded-card p-3.5',
        locked ? 'bg-distressed text-surface' : 'bg-accent text-accent-ink-deep',
      )}
    >
      <p className="flex justify-between text-2xs font-bold">
        <span>{locked ? 'Locked to a person' : 'Now'}</span>
        <span>{record ? (record.speech ? 'speaking' : 'silent') : 'not recording'}</span>
      </p>
      <p className="truncate text-figure-sm leading-none font-extrabold tracking-tight">
        {state ? STATES[state].label : '–'}
      </p>
      <p className="truncate text-xs font-semibold first-letter:uppercase">
        {locked ? HAND_OFF : (heard?.action ?? 'no action yet')}
        {!locked && record?.tone && ` · speed ${record.tone.speed}`}
      </p>
    </div>
  );
}

/** Every stage from the voice check to the action, in four columns: nothing moves as they fill. */
function Stages({
  records,
  index,
  engine,
  wave,
  running,
}: {
  records: DevRecord[];
  index: number;
  engine: DevEngine | null;
  wave: React.RefObject<Float32Array>;
  running: boolean;
}) {
  const record: DevRecord | undefined = records[index];
  const upTo = records.slice(0, index + 1);
  // A silent second has nothing from the model, so the last spoken one stays, dimmed, instead of blinking away.
  const heard = upTo.findLast((r) => r.p);
  const held = !!heard && heard !== record;
  const before = heard && upTo.slice(0, upTo.indexOf(heard)).findLast((r) => r.trace.memory);

  const trace = record?.trace;
  const model = heard?.trace;
  const memory = model?.memory;
  const tags = heard?.tags;
  const noGru = engine && !engine.gru ? 'This engine has no GRU of ours, so this stage is not used.' : null;
  const waiting = running ? 'Waiting for speech.' : 'Start the microphone to see this.';
  const empty = <Empty>{noGru ?? waiting}</Empty>;

  const locked = record?.latched;
  const allowed = locked ? [HAND_OFF] : upTo.findLast((r) => r.allowed)?.allowed;
  const action = locked ? HAND_OFF : heard?.action;
  const turns = upTo.flatMap((r) => (r.turn ? [r.turn] : []));
  const times = summarise(records.flatMap((r) => (r.speech && r.ms !== undefined ? [r.ms] : [])));

  return (
    <div className="grid min-h-0 flex-1 grid-cols-4 grid-rows-[minmax(0,1fr)] gap-3">
      <Column title="Hear" note={record && `second ${record.t}`}>
        <Stage id="mic" step={1} height="h-24" note={running ? 'live · last 5 s' : 'stopped'}>
          <div className="[&_canvas]:h-24">
            <Waveform samples={wave} />
          </div>
        </Stage>

        <Stage id="vad" step={2} height="h-28" note={trace && `${trace.voiced_s} s voiced`}>
          {record && trace ? (
            <>
              <LoudnessBars db={trace.frames_db} voiced={trace.voiced} threshold={trace.threshold_db} />
              <p className="flex items-center gap-1.5 overflow-hidden text-xs whitespace-nowrap">
                <Tag tone={record.speech ? 'accent' : 'neutral'}>{record.speech ? 'speech' : 'skipped'}</Tag>
                {record.skipped && <Tag>{record.skipped}</Tag>}
                {trace.pause && <Tag>turn ends</Tag>}
                {trace.peak >= 0.99 && <Tag tone="alert">clipping</Tag>}
                <span className="truncate font-mono text-muted">
                  {trace.level_db} dB, needs {trace.threshold_db}
                </span>
              </p>
            </>
          ) : (
            <Empty>{waiting}</Empty>
          )}
        </Stage>

        <Stage
          id="tagger"
          step={3}
          height="h-24"
          held={held && !!tags}
          note={
            engine && (!engine.tagger ? 'off' : tags && tags.cry_adult === undefined && 'no crying add-on')
          }
        >
          {tags ? (
            <Bars
              values={Object.entries(tags).filter((e): e is [string, number] => typeof e[1] === 'number')}
            />
          ) : (
            <Empty>{engine && !engine.tagger ? 'No tagger weights in backend/models/.' : waiting}</Empty>
          )}
        </Stage>

        <Stage id="phone" step={4} height="h-22" held={held} note="off by default">
          {model?.spectrum_in && model.spectrum_model ? (
            <>
              <Spectrum label="Recorded" db={model.spectrum_in} />
              <Spectrum label="Model hears" db={model.spectrum_model} />
            </>
          ) : (
            <Empty>{waiting}</Empty>
          )}
        </Stage>
      </Column>

      <Column title="Read the voice" note={heard && `from second ${heard.t}`}>
        <Stage
          id="encoder"
          step={5}
          height="h-28"
          held={held}
          note={model?.features && `${model.window_s} s window`}
        >
          {model?.features ? (
            <div className="grid grid-cols-3 gap-2">
              {[0, 1, 2].map((layer) => (
                <Heatmap
                  key={layer}
                  label={`Layer ${layer + 1}`}
                  columns={model.features!.map((s) => s[layer])}
                  height={90}
                />
              ))}
            </div>
          ) : (
            <Empty>{waiting}</Empty>
          )}
        </Stage>

        <Stage id="mix" step={6} height="h-15" held={held}>
          {model?.layer_weights ? (
            <Bars values={model.layer_weights.map((v, i) => [`Layer ${i + 1}`, v])} />
          ) : (
            empty
          )}
        </Stage>

        <Stage id="projection" step={7} height="h-21" held={held}>
          {model?.projection ? <Heatmap label="10 steps × 128 numbers" columns={model.projection} /> : empty}
        </Stage>

        <Stage id="memory" step={8} height="h-37" held={held}>
          {memory ? (
            <>
              {memory.map((layer, i) => (
                <Heatmap
                  key={i}
                  label={`Memory layer ${i + 1}`}
                  columns={layer.map((v) => [v])}
                  height={28}
                />
              ))}
              {before?.trace.memory && (
                <Heatmap
                  label="Change since the spoken second before"
                  columns={memory.at(-1)!.map((v, i) => [v - before.trace.memory!.at(-1)![i]])}
                  height={28}
                />
              )}
            </>
          ) : (
            empty
          )}
        </Stage>

        <Stage id="outputs" step={9} height="h-25" held={held}>
          {heard?.p ? (
            <>
              <Bars values={named(heard.p)} />
              <p className="font-mono text-xs text-muted">
                {heard.arousal == null || heard.valence == null
                  ? 'This engine gives no arousal or valence.'
                  : `arousal ${signed(heard.arousal)} · valence ${signed(heard.valence)}`}
              </p>
              {model?.logits && (
                <p className="font-mono text-2xs text-muted">
                  raw scores {model.logits.map(signed).join('  ')}
                </p>
              )}
              {model?.labels && (
                <>
                  <p className="pt-1 text-xs font-bold">All nine labels, before grouping into three</p>
                  <Bars values={Object.entries(model.labels)} />
                </>
              )}
            </>
          ) : (
            <Empty>{waiting}</Empty>
          )}
        </Stage>

        <Stage
          id="scaling"
          step={10}
          height="h-15"
          held={held}
          note={model?.m !== undefined && `m = ${model.m}`}
        >
          {model?.p_scaled ? <Bars values={named(model.p_scaled)} /> : <Empty>{waiting}</Empty>}
        </Stage>
      </Column>

      <Column title="Judge" note={heard && `from second ${heard.t}`}>
        <Stage id="reading" step={11} height="h-12" held={held}>
          {heard?.reading ? (
            <p className="flex flex-wrap items-center gap-1.5 text-xs">
              <StateTag state={heard.reading.state} confidence={heard.reading.confidence} />
              {record?.audio_problem && <Tag tone="alert">audio: {record.audio_problem}</Tag>}
              {(record?.red_flag ?? heard.reading.red_flag) && (
                <Tag tone="alert">{(record?.red_flag ?? heard.reading.red_flag)!.replace('_', ' ')}</Tag>
              )}
              {heard.reading.confidence < 0.5 && <Tag tone="alert">under 50%: unsure</Tag>}
              {heard.sound_helped && <Tag>{heard.sound_helped} made it distressed</Tag>}
              {heard.warming && <Tag>warm-up: nothing acts on it</Tag>}
            </p>
          ) : (
            <Empty>{waiting}</Empty>
          )}
        </Stage>

        <Stage id="brief" step={12} height="h-33" held={held}>
          <ScoreBars scores={heard?.scores ?? NO_SCORES} active={heard?.brief?.state} />
          <p className="truncate text-xs text-muted" title={heard?.brief?.why}>
            {heard?.brief?.why ?? waiting}
          </p>
        </Stage>

        <Stage
          id="ladder"
          step={13}
          height="h-13"
          held={held}
          note={heard?.ladder && `level ${heard.ladder.level}`}
        >
          {heard?.ladder ? (
            <p className="text-xs">
              Proposes <strong>{heard.ladder.proposed ?? 'nothing'}</strong>
              <span className="block text-muted">{heard.ladder.why}</span>
            </p>
          ) : (
            <Empty>{waiting}</Empty>
          )}
        </Stage>

        <div className="flex-none [&>section]:min-h-114">
          <VoiceChart records={records} />
        </div>
      </Column>

      <Column title="Decide" note={record && `second ${record.t}`}>
        <Now record={record} heard={heard} />

        <Stage id="latch" step={14} height="h-28">
          {trace ? (
            <div className="flex flex-col gap-1.5 text-xs">
              <p className="flex flex-wrap items-center gap-1.5">
                <Tag tone={trace.latch.latched ? 'danger' : 'accent'}>
                  {trace.latch.latched ? 'locked' : 'open'}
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
            <Empty>{waiting}</Empty>
          )}
        </Stage>

        <Stage id="action" step={15} height="h-32">
          <ul className="grid grid-cols-2 gap-1 text-xs">
            {ACTIONS.map((name) => (
              <li
                key={name}
                aria-current={name === action || undefined}
                className={cn(
                  'flex items-center rounded-lg px-2 py-1 leading-tight font-semibold first-letter:uppercase',
                  name === action ? 'bg-ink text-surface' : 'bg-surface-soft',
                  allowed && !allowed.includes(name) && 'text-muted line-through',
                )}
              >
                {name}
              </li>
            ))}
          </ul>
          <p className="truncate text-xs" title={record?.tone?.tone}>
            Tone: <strong>{record?.tone?.tone ?? (locked ? 'none, locked' : '–')}</strong>
          </p>
        </Stage>

        <Stage id="turn" step={16} height="h-28">
          <p className="flex items-center gap-1 overflow-hidden text-xs whitespace-nowrap">
            This turn so far:
            {trace?.turn_so_far.length ? (
              trace.turn_so_far.slice(-4).map((state, i) => <StateTag key={i} state={state} />)
            ) : (
              <span className="text-muted">nothing</span>
            )}
          </p>
          {turns
            .slice(-3)
            .reverse()
            .map((turn) => (
              <p key={turn.end} className="flex items-center gap-2 text-xs">
                <span className="w-16 font-mono text-muted">
                  {turn.start}–{turn.end} s
                </span>
                <StateTag state={turn.state} confidence={turn.confidence} />
              </p>
            ))}
        </Stage>

        <Stage id="timing" step={17} height="h-9" note={`target < ${LATENCY_BUDGET_MS} ms`}>
          <p className="truncate font-mono text-xs">
            total {record?.ms ?? '–'} ms · encoder {trace?.ms?.encoder ?? '–'} ms · network{' '}
            {trace?.ms?.network ?? '–'} ms
          </p>
          <p className={cn('font-mono text-xs', times && times.median > LATENCY_BUDGET_MS && 'text-warn')}>
            run: median {times?.median ?? '–'} ms · 95th {times?.p95 ?? '–'} ms
          </p>
        </Stage>
      </Column>
    </div>
  );
}

export function DevPage() {
  const { running, engine, records, error, backlog, wave, start, stop } = useDevSession();
  const [pushy, setPushy] = useState(false);
  const [vulnerable, setVulnerable] = useState(false);
  const [picked, setPicked] = useState<number | null>(null);
  const [take, setTake] = useState<string | null>(null);
  const chooser = useRef<HTMLInputElement>(null);

  const found = records.findIndex((r) => r.t === picked);
  const index = found < 0 ? records.length - 1 : found;
  // One line that is always there: the error, else what is running.
  const status =
    error ??
    (engine
      ? `${engine.engine} · ${engine.device} · m = ${engine.m}${take ? ` · ${take}` : ''}`
      : 'Your microphone or a team recording, one update per second. Nothing is saved.');

  const toggle = (label: string, on: boolean, set: (on: boolean) => void) => (
    <label className="flex flex-none items-center gap-1.5 text-xs font-semibold">
      <input type="checkbox" checked={on} disabled={running} onChange={(e) => set(e.target.checked)} />
      {label}
    </label>
  );

  return (
    <div className="mx-auto flex h-full max-w-400 flex-col gap-3">
      <div className="flex h-16 flex-none items-center gap-3 rounded-card bg-surface px-4">
        <div className="min-w-0 flex-1 leading-tight">
          <h1 className="text-lg font-extrabold">Dev: inside the pipeline</h1>
          <p
            role={error ? 'alert' : undefined}
            title={status}
            className={cn('truncate text-2xs', error ? 'font-bold text-distressed-ink' : 'text-muted')}
          >
            {status}
          </p>
        </div>
        {backlog >= 1 && <Tag tone="alert">{backlog.toFixed(1)} s behind</Tag>}
        {toggle('Keep asking to push for payment', pushy, setPushy)}
        {toggle('Vulnerable borrower', vulnerable, setVulnerable)}
        <Button variant="outline" disabled={running} onClick={() => chooser.current?.click()}>
          Play a take
        </Button>
        <Button
          variant={running ? 'primary' : 'accent'}
          className="w-40 flex-none"
          onClick={() => {
            setPicked(null);
            if (running) return void stop();
            setTake(null);
            void start({ pushy, vulnerable });
          }}
        >
          {running ? 'Stop' : 'Start microphone'}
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
      </div>

      <Timeline records={records} shown={records[index]} following={found < 0} onPick={setPicked} />

      <Stages records={records} index={index} engine={engine} wave={wave} running={running} />
    </div>
  );
}
