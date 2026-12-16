'use client';

import { useEffect, useRef, useState } from 'react';
import { ChatLine } from '@/components/ui/ChatLine/ChatLine';
import { Tag } from '@/components/ui/Tag/Tag';
import { get } from '@/lib/api';
import { cn } from '@/lib/cn';
import { NOTICE } from '@/lib/states';
import type { Borrower } from '@/lib/borrowers';
import type { DevRecord } from '@/lib/dev/types';
import type { Ticket } from '@/lib/tickets';
import { BACKUP, HandoffPopup } from './HandoffPopup';
import { CallStats } from './CallStats';
import { ProfileCard } from './ProfileCard';
import { RightPane, WITH_PANE } from './RightPane';
import { TicketCard } from './TicketCard';
import { VoiceChart } from './VoiceChart';

/** The newest real phone call, from GET /calls/phone. */
export interface PhoneInfo {
  id: string;
  borrower: string;
  borrower_id: string | null;
  overdue: number;
  live: boolean;
}

interface Follow {
  records: DevRecord[];
  lines: { at_s: number; speaker: 'ai' | 'cust' | 'sys'; text: string }[];
  ended: boolean;
  ticket: Ticket | null;
}

interface Line {
  from: 'agent' | 'borrower' | 'system';
  at: string;
  text: string;
  alert?: boolean;
}

const PANEL = 'rounded-card bg-surface';
const SPEAKERS = { ai: 'agent', cust: 'borrower', sys: 'system' } as const;
const LOCKED = 'Locked to a person: ';
/** Asked twice a second; once the call has ended, a few more times for its ticket. */
const EVERY_MS = 500;
const AFTER_END = 6;

const clock = (seconds: number) =>
  `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;

/** A call that is happening on a phone: the same screen as a live call, but only watching. */
export function PhoneCall({ info, borrower }: { info: PhoneInfo; borrower?: Borrower }) {
  const [records, setRecords] = useState<DevRecord[]>([]);
  const [lines, setLines] = useState<Line[]>([]);
  const [ended, setEnded] = useState(false);
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [takenBy, setTakenBy] = useState<string | null>(null);
  const [lost, setLost] = useState(false);
  const list = useRef<HTMLUListElement | null>(null);

  useEffect(() => {
    setRecords([]);
    setLines([]);
    setEnded(false);
    setTicket(null);
    setTakenBy(null);
    setLost(false);
    const seen = { records: 0, lines: 0, after: 0 };
    let timer: ReturnType<typeof setTimeout>;
    let gone = false;
    const tick = async () => {
      let again = true;
      try {
        const now = await get<Follow>(`calls/${info.id}/follow?records=${seen.records}&lines=${seen.lines}`);
        if (gone) return;
        setLost(false);
        seen.records += now.records.length;
        seen.lines += now.lines.length;
        if (now.records.length) setRecords((old) => [...old, ...now.records]);
        if (now.lines.length) {
          setLines((old) => [
            ...old,
            ...now.lines.map(({ at_s, speaker, text }) => ({
              from: SPEAKERS[speaker],
              at: clock(at_s),
              text,
              alert: speaker === 'sys' && text.startsWith('Locked'),
            })),
          ]);
        }
        setEnded(now.ended);
        setTicket(now.ticket);
        if (now.ended && (now.ticket || ++seen.after >= AFTER_END)) again = false;
      } catch {
        if (!gone) setLost(true);
      }
      if (again && !gone) timer = setTimeout(tick, EVERY_MS);
    };
    void tick();
    return () => {
      gone = true;
      clearTimeout(timer);
    };
  }, [info.id]);

  useEffect(() => {
    list.current?.lastElementChild?.scrollIntoView({ block: 'nearest' });
  }, [lines]);

  const lockLine = lines.find((l) => l.from === 'system' && l.text.startsWith(LOCKED));
  const lock = lockLine && { reason: lockLine.text.slice(LOCKED.length), at: lockLine.at };
  const locked = lock !== undefined;
  const last = records.at(-1);
  const heard = records.findLast((r) => r.scores);
  const status = locked ? 'With a person' : ended ? 'Ended' : 'On the phone';

  return (
    <>
      {lock && takenBy === null && !ended && (
        <HandoffPopup
          reason={lock.reason}
          at={lock.at}
          borrower={info.borrower}
          overdue={info.overdue}
          state={heard?.brief?.state}
          ticket={ticket}
          onTake={() => setTakenBy('you')}
          onSend={() => setTakenBy(BACKUP)}
        />
      )}
      <div className={WITH_PANE}>
        <section className={cn(PANEL, 'flex min-h-0 flex-col')}>
          <header className="flex flex-wrap items-center gap-2 border-b border-line-soft p-3">
            <h1 className="text-sm font-bold">Phone call with {info.borrower}</h1>
            <Tag tone={locked ? 'alert' : ended ? 'neutral' : 'accent'}>{status}</Tag>
            {lost && <Tag tone="alert">Lost the backend</Tag>}
          </header>
          {!lock && records.some((r) => r.notice) && (
            <p role="status" className="bg-alert-soft px-3 py-2 text-xs font-semibold text-alert-ink">
              {NOTICE}
            </p>
          )}
          {lock && (
            <p className="bg-alert-soft px-3 py-2 text-xs font-semibold text-alert-ink">
              Locked to a person at {lock.at} · {lock.reason}
              {takenBy && ` · taken by ${takenBy} (simulated)`}
            </p>
          )}
          <ul
            ref={list}
            aria-live="polite"
            className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-3"
          >
            {lines.length === 0 && <li className="text-xs text-muted">Waiting for the first words…</li>}
            {lines.map(({ from, at, text, alert }, i) => (
              <ChatLine
                key={i}
                from={from}
                alert={alert}
                label={
                  from === 'system'
                    ? undefined
                    : `${from === 'agent' ? 'Ava' : 'Borrower (as heard)'} · ${at}`
                }
              >
                {from === 'system' ? `${at} · ${text}` : text}
              </ChatLine>
            ))}
          </ul>
        </section>
        <RightPane
          below={
            <>
              <VoiceChart records={records} locked={locked} />
              <CallStats records={records} />
            </>
          }
          voice={{
            state: heard?.brief?.state,
            scores: heard?.scores,
            energy: heard?.arousal,
            mood: heard?.valence,
            action: locked ? 'hand off to a human' : heard?.action,
            allowed: locked ? ['hand off to a human'] : records.findLast((r) => r.allowed)?.allowed,
            tone: locked ? 'none, locked' : last?.tone?.tone,
            speed: locked ? undefined : last?.tone?.speed,
            why: lock?.reason ?? last?.reason ?? heard?.reason,
            vulnerable: borrower?.vulnerable,
          }}
        >
          {borrower && <ProfileCard borrower={borrower} />}
          <TicketCard ticket={ticket} />
        </RightPane>
      </div>
    </>
  );
}
