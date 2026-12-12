'use client';

import { useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { ChatLine } from '@/components/ui/ChatLine/ChatLine';
import { ScoreBars, type Scores } from '@/components/ui/ScoreBars/ScoreBars';
import { Tag } from '@/components/ui/Tag/Tag';
import { get, post } from '@/lib/api';
import { cn } from '@/lib/cn';
import type { DevRecord, Tone } from '@/lib/dev/types';
import { useDevSession } from '@/lib/dev/use-dev-session';
import { hush, speak } from '@/lib/speak';

interface Line {
  from: 'agent' | 'borrower' | 'system';
  at: string;
  text: string;
  alert?: boolean;
}

interface Reply {
  text: string;
  line: string | null;
  /** Set when the tone is not the one of the last reply. */
  change: string | null;
  tone: Tone | null;
  latched: boolean;
  reason: string;
}

interface SavedCall {
  started_at: string;
  status: 'ai' | 'human' | 'ended';
  latch_reason: string | null;
  lines: { at_s: number; speaker: 'ai' | 'cust' | 'sys'; text: string }[];
}

type Phase = 'idle' | 'saved' | 'starting' | 'speaking' | 'listening' | 'thinking' | 'person' | 'ended';

const PHASES: Record<Phase, string> = {
  idle: '',
  saved: 'Saved',
  starting: 'Starting…',
  speaking: 'Ava is speaking',
  listening: 'Listening',
  thinking: 'Ava is thinking',
  person: 'With a person',
  ended: 'Ended',
};

const PANEL = 'rounded-card border border-line bg-surface';
const NO_SCORES: Scores = { calm: null, stressed: null, angry: null, distressed: null, resigned: null };
/** The room still rings with the agent's last word for a moment after it ends. */
const ECHO_MS = 300;

const SPEAKERS = { ai: 'agent', cust: 'borrower', sys: 'system' } as const;

const clock = (seconds: number) =>
  `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;
const signed = (v?: number | null) => (v == null ? '–' : `${v >= 0 ? '+' : ''}${v.toFixed(2)}`);

/** What the voice says now, beside the conversation. */
function Voice({
  heard,
  last,
  lockedBecause,
}: {
  heard?: DevRecord;
  last?: DevRecord;
  lockedBecause: string | null;
}) {
  const locked = lockedBecause !== null;
  const facts = [
    ['Energy', signed(heard?.arousal)],
    ['Mood', signed(heard?.valence)],
    ['Tone', locked ? 'none, locked' : (last?.tone?.tone ?? '–')],
    ['Speed', locked ? '–' : (last?.tone?.speed.toFixed(2) ?? '–')],
    ['Action', locked ? 'hand off to a human' : (heard?.action ?? '–')],
    ['Why', lockedBecause ?? last?.reason ?? heard?.reason ?? '–'],
  ];

  return (
    <aside
      className={cn(PANEL, 'flex flex-col gap-4 overflow-y-auto p-3')}
      aria-label="How the borrower sounds"
    >
      <h2 className="text-sm font-bold">How they sound</h2>
      <ScoreBars scores={heard?.scores ?? NO_SCORES} active={heard?.brief?.state} />
      <dl className="grid grid-cols-[3.5rem_1fr] gap-x-2 gap-y-1.5 text-xs">
        {facts.map(([name, value]) => (
          <div key={name} className="contents">
            <dt className="text-muted">{name}</dt>
            <dd className="font-semibold first-letter:uppercase">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-auto text-2xs text-muted">
        Voice only: the words never reach these scores. Stressed and resigned need 15 seconds of speech first.
      </p>
    </aside>
  );
}

/** A whole call: the agent greets, listens, answers in the tone the voice calls for, or hands off. */
export function LiveCall({ hidden }: { hidden: boolean }) {
  const [phase, setPhase] = useState<Phase>('idle');
  const [lines, setLines] = useState<Line[]>([]);
  const [saved, setSaved] = useState<SavedCall | null>(null);
  const [lockedBecause, setLockedBecause] = useState<string | null>(null);
  const call = useRef({
    id: '',
    handoff: '',
    started: 0,
    over: true,
    busy: false,
    turn: false,
    checkedIn: false,
  });
  const list = useRef<HTMLUListElement | null>(null);

  const add = (from: Line['from'], text: string, alert?: boolean) => {
    const at = clock((Date.now() - call.current.started) / 1000);
    setLines((old) => [...old, { from, at, text, alert }]);
  };

  /** The microphone is ignored while the agent speaks. */
  const say = async (text: string, speed: number) => {
    const { current } = call;
    session.mute(true);
    setPhase('speaking');
    add('agent', text);
    await speak(text, speed);
    await new Promise((resolve) => setTimeout(resolve, ECHO_MS));
    if (current.over) return;
    if (text.includes('?')) await post(`calls/${current.id}/asked`);
    session.mute(false);
    setPhase('listening');
  };

  /** Final, whatever caused it: the agent stops, says one fixed line, and is never asked again. */
  const handOff = async (reason: string) => {
    const { current } = call;
    if (current.over) return;
    current.over = true;
    setLockedBecause(reason);
    session.mute(true);
    hush();
    setPhase('person');
    add('system', `Locked to a person: ${reason}`, true);
    add('agent', current.handoff);
    void speak(current.handoff);
    await post(`calls/${current.id}/handoff`, { reason }).catch(() => {});
    session.stop();
  };

  const answer = async () => {
    const { current } = call;
    current.busy = true;
    current.turn = false;
    setPhase('thinking');
    try {
      const reply = await post<Reply>(`calls/${current.id}/reply`);
      if (current.over) return;
      if (reply.text) add('borrower', reply.text);
      if (reply.latched) return void handOff(reply.reason);
      if (reply.line && reply.tone) {
        if (reply.change) add('system', reply.change);
        await say(reply.line, reply.tone.speed);
      } else {
        setPhase('listening');
      }
    } catch (e) {
      void handOff(`the agent could not answer. ${(e as Error).message}`);
    } finally {
      current.busy = false;
    }
  };

  const onRecord = (record: DevRecord) => {
    const { current } = call;
    if (current.over) return;
    if (record.latched) return void handOff(record.reason ?? 'safety latch');
    if (record.speech) current.checkedIn = false;
    if (record.turn) current.turn = true;
    const quiet = !record.speech && !record.skipped;
    const noAnswer = record.red_flag === 'no_response' && !current.checkedIn;
    if (current.busy || !quiet || !(current.turn || noAnswer)) return;
    if (!current.turn) current.checkedIn = true; // one check-in per silence
    void answer();
  };

  const session = useDevSession({ onRecord, onLost: () => void handOff('the connection was lost') });

  const begin = async () => {
    hush();
    call.current.started = Date.now();
    setLines([]);
    setLockedBecause(null);
    setPhase('starting');
    const info = await session.start({ pushy: true, save: true }, true);
    if (!info) return setPhase('idle');
    const { id, handoff, greeting } = info;
    const now = {
      id,
      handoff,
      started: Date.now(),
      over: false,
      busy: false,
      turn: false,
      checkedIn: false,
    };
    call.current = now;
    try {
      await say(greeting, 1);
    } catch {
      if (call.current === now) void handOff('the connection was lost');
    }
  };

  const end = () => {
    call.current.over = true;
    hush();
    session.stop();
    add('system', 'Call ended');
    setPhase('ended');
  };

  useEffect(
    () => () => {
      call.current.over = true;
      hush();
    },
    [],
  );
  // The last call is still here after a reload.
  useEffect(() => {
    get<SavedCall | null>('calls/latest')
      .then((saved) => {
        if (!saved || call.current.started) return;
        setPhase('saved');
        setSaved(saved);
        setLockedBecause(saved.latch_reason);
        setLines(
          saved.lines.map(({ at_s, speaker, text }) => ({
            from: SPEAKERS[speaker],
            at: clock(at_s),
            text,
            alert: speaker === 'sys' && text.startsWith('Locked'),
          })),
        );
      })
      .catch(() => {}); // without it, the page simply offers a new call
  }, []);
  useEffect(() => {
    list.current?.lastElementChild?.scrollIntoView({ block: 'nearest' });
  }, [lines]);

  const live = phase === 'speaking' || phase === 'listening' || phase === 'thinking';
  const last = session.records.at(-1);
  const heard = session.records.findLast((r) => r.scores);

  if (phase === 'idle' || phase === 'starting')
    return (
      <section className={cn(PANEL, 'grid place-items-center p-6', hidden && 'hidden')}>
        <div className="flex max-w-sm flex-col items-center gap-3 text-center">
          <h1 className="text-lg font-extrabold">Live call</h1>
          <p className="text-xs text-muted">
            Ava talks, you answer. How you sound changes her tone, or hands the call to a person.
          </p>
          <Button onClick={begin} disabled={phase === 'starting'} className="disabled:opacity-40">
            {phase === 'starting' ? PHASES.starting : 'Start talking live'}
          </Button>
          {session.error && (
            <p
              role="alert"
              className="rounded-card bg-alert-soft px-3 py-2 text-xs font-semibold text-alert-ink"
            >
              {session.error}
            </p>
          )}
        </div>
      </section>
    );

  return (
    <div className={cn('grid min-h-0 grid-cols-[minmax(0,1fr)_17rem] gap-3', hidden && 'hidden')}>
      <section className={cn(PANEL, 'flex min-h-0 flex-col')}>
        <header className="flex flex-wrap items-center gap-2 border-b border-line-soft p-3">
          <h1 className="text-sm font-bold">
            {phase === 'saved' && saved
              ? `Last call, ${new Date(saved.started_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}`
              : 'Live call'}
          </h1>
          <Tag tone={phase === 'person' ? 'alert' : phase === 'listening' ? 'accent' : 'neutral'}>
            {PHASES[phase]}
          </Tag>
          {phase === 'saved' && lockedBecause && <Tag tone="alert">Handed to a person</Tag>}
          <span className="mr-auto" />
          {live ? (
            <>
              <Button size="sm" variant="alert" onClick={() => handOff('asked for a person')}>
                Talk to a person
              </Button>
              <Button size="sm" variant="outline" onClick={end}>
                End call
              </Button>
            </>
          ) : (
            <Button size="sm" onClick={begin}>
              Start a new call
            </Button>
          )}
        </header>
        <ul ref={list} aria-live="polite" className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-3">
          {lines.map(({ from, at, text, alert }, i) => (
            <ChatLine
              key={i}
              from={from}
              alert={alert}
              label={from === 'system' ? undefined : `${from === 'agent' ? 'Ava' : 'You (as heard)'} · ${at}`}
            >
              {from === 'system' ? `${at} · ${text}` : text}
            </ChatLine>
          ))}
        </ul>
      </section>
      <Voice heard={heard} last={last} lockedBecause={lockedBecause} />
    </div>
  );
}
