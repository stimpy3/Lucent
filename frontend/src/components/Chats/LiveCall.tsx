'use client';

import { useEffect, useRef, useState } from 'react';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { SegmentedControl } from '@/components/ui/SegmentedControl/SegmentedControl';
import { ChatLine } from '@/components/ui/ChatLine/ChatLine';
import { Tag } from '@/components/ui/Tag/Tag';
import { TalkOverSwitch } from '@/components/Talk/TalkOverSwitch';
import { get, post } from '@/lib/api';
import { cn } from '@/lib/cn';
import { NOTICE } from '@/lib/states';
import type { Borrower } from '@/lib/borrowers';
import type { DevRecord, Tone } from '@/lib/dev/types';
import { useDevSession } from '@/lib/dev/use-dev-session';
import { hush, speak } from '@/lib/speak';
import type { Ticket } from '@/lib/tickets';
import { BACKUP, HandoffPopup } from './HandoffPopup';
import { CallStats } from './CallStats';
import { ProfileCard } from './ProfileCard';
import { RightPane, WITH_PANE } from './RightPane';
import { TicketCard } from './TicketCard';
import { VoiceChart } from './VoiceChart';

interface Line {
  from: 'agent' | 'borrower' | 'system';
  at: string;
  text: string;
  alert?: boolean;
}

interface Reply {
  text: string;
  line: string | null;
  audio?: string | null;
  /** Set when the tone is not the one of the last reply. */
  change: string | null;
  tone: Tone | null;
  latched: boolean;
  /** This line is the goodbye: a ticket was agreed, or nobody answered. */
  ended: boolean;
  reason: string;
}

interface SavedCall {
  started_at: string;
  status: 'ai' | 'human' | 'ended';
  latch_reason: string | null;
  ticket: Ticket | null;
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

/** The call is with a person. */
interface Locked {
  reason: string;
  at: string;
  /** Waiting in the popup for someone to take it. */
  popup: boolean;
  takenBy?: string;
}

const PANEL = 'rounded-card bg-surface';
/** The room still rings with the agent's last word for a moment after it ends. */
const ECHO_MS = 300;

const SPEAKERS = { ai: 'agent', cust: 'borrower', sys: 'system' } as const;

const clock = (seconds: number) =>
  `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;

interface Props {
  borrower: Borrower;
  hidden: boolean;
  /** Who another call is on with: only one can be on at a time. */
  busyWith: string | null;
  onLive: (borrowerId: string, live: boolean) => void;
}

/** A whole call: the agent greets, listens, answers in the tone the voice calls for, or hands off. */
export function LiveCall({ borrower, hidden, busyWith, onLive }: Props) {
  const [phase, setPhase] = useState<Phase>('idle');
  const [lines, setLines] = useState<Line[]>([]);
  const [saved, setSaved] = useState<SavedCall | null>(null);
  const [lock, setLock] = useState<Locked | null>(null);
  const [lang, setLang] = useState<'hi' | 'en'>('hi');
  const [talkOver, setTalkOver] = useState(true);
  /** The Sarvam Ava is on: she speaks Hindi as well. */
  const [voiced, setVoiced] = useState(false);
  useEffect(() => {
    get<{ voice?: string }>('health')
      .then((health) => setVoiced(Boolean(health.voice)))
      .catch(() => {});
  }, []);
  const call = useRef({
    id: '',
    handoff: '',
    handoffAudio: null as string | null | undefined,
    borrower: borrower.name,
    overdue: borrower.overdue as number | undefined,
    speed: 1,
    /** As this call was started, whatever the box says now. */
    started: 0,
    over: true,
    busy: false,
    turn: false,
    noticed: false,
  });
  const [ticket, setTicket] = useState<Ticket | null>();
  /** For the next call. */
  const list = useRef<HTMLUListElement | null>(null);

  const add = (from: Line['from'], text: string, alert?: boolean) => {
    const at = clock((Date.now() - call.current.started) / 1000);
    setLines((old) => [...old, { from, at, text, alert }]);
  };

  /** The microphone is ignored while the agent speaks, unless the line may be cut off by speaking over it. */
  const say = async (text: string, speed: number, audio?: string | null, cuttable = false) => {
    const { current } = call;
    let cut = false;
    const stopHer = () => {
      cut = true;
      hush();
    };
    session.mute(true, cuttable && talkOver ? stopHer : undefined);
    setPhase('speaking');
    add('agent', text);
    await speak(text, speed, audio);
    if (!cut) {
      session.mute(true); // the line is over: nothing left to cut
      await new Promise((resolve) => setTimeout(resolve, ECHO_MS));
    }
    if (current.over) return;
    // After every line, whatever it says: the words must not decide whether silence counts.
    await post(`calls/${current.id}/asked`);
    session.mute(false);
    setPhase('listening');
  };

  /** Final, whatever caused it: the agent stops, says one fixed line, and is never asked again. */
  const handOff = async (reason: string) => {
    const { current } = call;
    if (current.over) return;
    current.over = true;
    setLock({ reason, at: clock((Date.now() - current.started) / 1000), popup: true });
    session.mute(true);
    hush();
    setPhase('person');
    add('system', `Locked to a person: ${reason}`, true);
    add('agent', current.handoff);
    void speak(current.handoff, current.speed, current.handoffAudio);
    await post(`calls/${current.id}/handoff`, { reason }).catch(() => {});
    setTicket(await session.stop());
  };

  const take = (takenBy: string, line: string) => {
    setLock((old) => old && { ...old, popup: false, takenBy });
    add('system', `${line} (simulated)`);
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
        if (reply.ended) return void end(reply.line, reply.tone.speed, reply.audio);
        await say(reply.line, reply.tone.speed, reply.audio, true);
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
    if (record.notice && !current.noticed) {
      current.noticed = true;
      add('system', NOTICE, true);
    }
    if (record.talk_over) {
      add('system', `Talked over Ava (${record.talk_over})${record.easing ? ': she eases off' : ''}`);
    }
    if (record.turn) current.turn = true;
    const quiet = !record.speech && !record.skipped;
    const noAnswer = record.red_flag === 'no_response';
    if (current.busy || !quiet || !(current.turn || noAnswer)) return;
    void answer();
  };

  const session = useDevSession({ onRecord, onLost: () => void handOff('the connection was lost') });

  const begin = async () => {
    hush();
    call.current.started = Date.now();
    setLines([]);
    setLock(null);
    setTicket(undefined);
    setPhase('starting');
    const info = await session.start({ pushy: true, save: true, borrower: borrower.borrower_id, lang }, true);
    if (!info) return setPhase('idle');
    const { id, handoff, greeting, overdue, speed } = info;
    const now = {
      id,
      handoff,
      handoffAudio: info.handoff_audio,
      borrower: info.borrower,
      overdue,
      speed,
      started: Date.now(),
      over: false,
      busy: false,
      turn: false,
      noticed: false,
    };
    call.current = now;
    try {
      await say(greeting, info.speed, info.audio);
    } catch {
      if (call.current === now) void handOff('the connection was lost');
    }
  };

  /** Over before the goodbye is spoken, so nothing can be added to a call that is settled. */
  const end = async (goodbye?: string, speed?: number, audio?: string | null) => {
    call.current.over = true;
    hush();
    if (goodbye) {
      add('agent', goodbye);
      void speak(goodbye, speed, audio);
    }
    add('system', 'Call ended');
    setPhase('ended');
    setTicket(await session.stop());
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
    get<SavedCall | null>(`calls/latest?borrower=${borrower.borrower_id}`)
      .then((saved) => {
        if (!saved || call.current.started) return;
        setPhase('saved');
        setSaved(saved);
        const locking = saved.lines.find((l) => l.speaker === 'sys' && l.text.startsWith('Locked'));
        if (saved.latch_reason) {
          setLock({ reason: saved.latch_reason, at: clock(locking?.at_s ?? 0), popup: false });
        }
        setTicket(saved.ticket);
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
  }, [borrower.borrower_id]);
  useEffect(() => {
    list.current?.lastElementChild?.scrollIntoView({ block: 'nearest' });
  }, [lines]);

  const live = phase === 'speaking' || phase === 'listening' || phase === 'thinking';
  const last = session.records.at(-1);
  const heard = session.records.findLast((r) => r.scores);

  const locked = lock !== null;
  const onCall = live || phase === 'starting';
  useEffect(() => onLive(borrower.borrower_id, onCall), [onLive, borrower.borrower_id, onCall]);
  const elsewhere = busyWith && (
    <p className="text-xs font-semibold text-muted">On a call with {busyWith}.</p>
  );

  return (
    <>
      {/* Outside the part that hides, so it shows over a sample chat too. */}
      {lock?.popup && (
        <HandoffPopup
          reason={lock.reason}
          at={lock.at}
          borrower={call.current.borrower}
          overdue={call.current.overdue}
          state={heard?.brief?.state}
          ticket={ticket}
          onTake={() => take('you', 'You took the call')}
          onSend={() => take(BACKUP, `Sent to ${BACKUP}`)}
        />
      )}
      <div className={cn(WITH_PANE, hidden && 'hidden')}>
        {phase === 'idle' || phase === 'starting' ? (
          <section className={cn(PANEL, 'grid place-items-center p-6')}>
            <div className="flex max-w-sm flex-col items-center gap-3 text-center">
              <Avatar size="2xl" tone="accent">
                <Icon name="user" size={28} />
              </Avatar>
              <h1 className="text-lg font-extrabold">{borrower.name}</h1>
              <p className="text-xs text-muted">
                Ava talks, you answer. How you sound changes her tone, or hands the call to a person.
              </p>
              {voiced && (
                <SegmentedControl
                  label="Language"
                  options={[
                    { id: 'hi', label: 'Hindi' },
                    { id: 'en', label: 'English' },
                  ]}
                  value={lang}
                  onChange={setLang}
                />
              )}
              <TalkOverSwitch on={talkOver} onChange={setTalkOver} />
              <Button variant="accent" onClick={begin} disabled={phase === 'starting' || busyWith !== null}>
                <Icon name="phone" />
                {phase === 'starting' ? PHASES.starting : 'Start talking live'}
              </Button>
              {elsewhere}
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
        ) : (
          <section className={cn(PANEL, 'flex min-h-0 flex-col')}>
            <header className="flex flex-wrap items-center gap-2 border-b border-line-soft p-3">
              <h1 className="text-sm font-bold">
                {phase === 'saved' && saved
                  ? `Last call, ${new Date(saved.started_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}`
                  : `Call with ${borrower.name}`}
              </h1>
              <Tag
                dot={live}
                tone={
                  phase === 'person'
                    ? 'alert'
                    : phase === 'listening'
                      ? 'calm'
                      : phase === 'speaking'
                        ? 'accent'
                        : phase === 'thinking'
                          ? 'stressed'
                          : 'neutral'
                }
              >
                {PHASES[phase]}
              </Tag>
              {phase === 'saved' && locked && <Tag tone="alert">Handed to a person</Tag>}
              <span className="mr-auto" />
              {live ? (
                <>
                  <TalkOverSwitch on={talkOver} onChange={setTalkOver} />
                  <Button size="sm" variant="alert" onClick={() => handOff('asked for a person')}>
                    Talk to a person
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => end()}>
                    End call
                  </Button>
                </>
              ) : (
                <>
                  <Button size="sm" variant="accent" onClick={begin} disabled={busyWith !== null}>
                    Start a new call
                  </Button>
                  {elsewhere}
                </>
              )}
            </header>
            {!lock && session.records.some((r) => r.notice) && (
              <p role="status" className="enter bg-alert-soft px-3 py-2 text-xs font-semibold text-alert-ink">
                {NOTICE}
              </p>
            )}
            {lock && (
              <p className="enter bg-alert-soft px-3 py-2 text-xs font-semibold text-alert-ink">
                Locked to a person at {lock.at} · {lock.reason}
                {lock.takenBy && ` · taken by ${lock.takenBy} (simulated)`}
              </p>
            )}
            <ul
              ref={list}
              aria-live="polite"
              className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-3"
            >
              {lines.map(({ from, at, text, alert }, i) => (
                <ChatLine
                  key={i}
                  from={from}
                  alert={alert}
                  label={
                    from === 'system' ? undefined : `${from === 'agent' ? 'Ava' : 'You (as heard)'} · ${at}`
                  }
                >
                  {from === 'system' ? `${at} · ${text}` : text}
                </ChatLine>
              ))}
            </ul>
          </section>
        )}
        <RightPane
          below={
            <>
              <VoiceChart
                records={session.records}
                locked={locked}
                note={phase === 'saved' ? 'A reloaded call has no graph.' : undefined}
              />
              {phase !== 'saved' && <CallStats records={session.records} />}
            </>
          }
          voice={{
            state: heard?.brief?.state,
            scores: heard?.scores,
            energy: heard?.arousal,
            mood: heard?.valence,
            action: locked ? 'hand off to a human' : heard?.action,
            allowed: locked ? ['hand off to a human'] : session.records.findLast((r) => r.allowed)?.allowed,
            tone: locked ? 'none, locked' : last?.tone?.tone,
            speed: locked ? undefined : last?.tone?.speed,
            why: lock?.reason ?? last?.reason ?? heard?.reason,
            vulnerable: phase !== 'saved' && borrower.vulnerable,
          }}
        >
          <ProfileCard borrower={borrower} />
          <TicketCard ticket={ticket} />
        </RightPane>
      </div>
    </>
  );
}
