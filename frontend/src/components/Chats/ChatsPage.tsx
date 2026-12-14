'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { ChatLine } from '@/components/ui/ChatLine/ChatLine';
import { Tag } from '@/components/ui/Tag/Tag';
import { get } from '@/lib/api';
import { type Borrower, rupees } from '@/lib/borrowers';
import { cn } from '@/lib/cn';
import type { Ticket } from '@/lib/tickets';
import { LiveCall } from './LiveCall';
import { PhoneCall, type PhoneInfo } from './PhoneCall';
import { RightPane, WITH_PANE } from './RightPane';
import { SAMPLES, type SampleChat } from './samples';
import { TicketCard } from './TicketCard';
import { VoiceChart } from './VoiceChart';

const PANEL = 'rounded-card bg-surface';

const SPEAKERS = { agent: 'Ava', borrower: '', system: '' };
const PHONE = 'phone-call';

function Sample({ chat }: { chat: SampleChat }) {
  return (
    <section className={cn(PANEL, 'flex min-h-0 flex-col')}>
      <header className="flex items-center gap-2 border-b border-line-soft p-3">
        <div className="mr-auto leading-tight">
          <h1 className="text-sm font-bold">{chat.name}</h1>
          <p className="text-2xs text-muted">{chat.about}</p>
        </div>
        <Tag tone={chat.lines.some((line) => line.alert) ? 'alert' : 'neutral'}>{chat.outcome}</Tag>
        <Tag tone="outline">Sample</Tag>
      </header>
      <ul className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-3">
        {chat.lines.map(({ from, at, text, alert }, i) => (
          <ChatLine
            key={i}
            from={from}
            alert={alert}
            label={from === 'system' ? undefined : `${SPEAKERS[from] || chat.name} · ${at}`}
          >
            {from === 'system' ? `${at} · ${text}` : text}
          </ChatLine>
        ))}
      </ul>
    </section>
  );
}

export function ChatsPage() {
  const [chosen, setOpen] = useState<string | null>(null);
  const [borrowers, setBorrowers] = useState<Borrower[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  /** The borrower a call is on with now. */
  const [liveId, setLiveId] = useState<string | null>(null);
  const [tickets, setTickets] = useState<Ticket[] | null>(null);
  /** The newest real phone call. A new one opens by itself. */
  const [phone, setPhone] = useState<PhoneInfo | null>(null);
  const seen = useRef<string | null>(null);
  useEffect(() => {
    const look = () =>
      get<PhoneInfo | null>('calls/phone')
        .then((now) => {
          setPhone(now);
          if (now?.live && seen.current !== now.id) {
            seen.current = now.id;
            setOpen(PHONE);
          }
        })
        .catch(() => {}); // the backend may be down: the page says so elsewhere
    void look();
    const timer = setInterval(look, 1000);
    return () => clearInterval(timer);
  }, []);
  useEffect(() => {
    get<Ticket[] | null>('tickets')
      .then(setTickets)
      .catch(() => {}); // without them, the card says so
    get<Borrower[]>('borrowers')
      .then(setBorrowers)
      .catch((e: Error) => setProblem(`No borrowers: start or restart the backend. ${e.message}`));
  }, []);
  const onLive = useCallback(
    (id: string, live: boolean) => setLiveId((old) => (live ? id : old === id ? null : old)),
    [],
  );
  const open = chosen ?? borrowers[0]?.borrower_id;
  const sample = SAMPLES.find(({ id }) => id === open);
  const busy = borrowers.find((b) => b.borrower_id === liveId);
  const chats = [
    ...(phone
      ? [
          {
            id: PHONE,
            name: `Phone call: ${phone.borrower}`,
            about: phone.live ? 'On the phone now' : 'Ended',
            tag: <Tag tone={phone.live ? 'alert' : 'neutral'}>{phone.live ? 'Live' : 'Ended'}</Tag>,
            who: phone.borrower,
            on: phone.live,
          },
        ]
      : []),
    ...borrowers.map((b) => ({
      id: b.borrower_id,
      name: b.name,
      about: `${rupees(b.overdue)} · ${b.days_late} days late`,
      tag: (
        <Tag tone={b.borrower_id === liveId ? 'calm' : 'accent'}>
          {b.borrower_id === liveId ? 'On call' : 'Live'}
        </Tag>
      ),
      who: b.name,
      on: b.borrower_id === liveId,
    })),
    ...SAMPLES.map(({ id, name, about }) => ({
      id,
      name,
      about,
      tag: <Tag>Sample</Tag>,
      who: name,
      on: false,
    })),
  ];

  return (
    <div className="mx-auto grid h-full max-w-350 grid-cols-[15.5rem_minmax(0,1fr)] grid-rows-[minmax(0,1fr)] gap-3">
      <nav aria-label="Chats" className={cn(PANEL, 'flex flex-col gap-1 overflow-y-auto p-2')}>
        {problem && (
          <p role="alert" className="rounded-control bg-alert-soft p-2 text-xs font-semibold text-alert-ink">
            {problem}
          </p>
        )}
        {chats.map(({ id, name, about, tag, who, on }) => (
          <button
            key={id}
            type="button"
            aria-current={id === open || undefined}
            onClick={() => setOpen(id)}
            className={cn(
              'flex items-center gap-2 rounded-full p-2 pr-2.5 text-left leading-tight',
              id === open ? 'bg-ink text-surface' : 'hover:bg-surface-sunken',
            )}
          >
            <span className="relative">
              <Avatar size="xs" tone={id === open ? 'accent' : 'soft'}>
                {who
                  .split(' ')
                  .map((part) => part[0])
                  .join('')
                  .toUpperCase()}
              </Avatar>
              {on && (
                <span className="absolute -right-0.5 -bottom-0.5 size-2.5 animate-pulse rounded-full border-2 border-surface bg-calm motion-reduce:animate-none" />
              )}
            </span>
            <span className="mr-auto min-w-0">
              <span className="block truncate text-body font-bold">{name}</span>
              <span
                className={cn('block truncate text-2xs', id === open ? 'text-muted-inverse' : 'text-muted')}
              >
                {about}
              </span>
            </span>
            {tag}
          </button>
        ))}
      </nav>
      {phone && open === PHONE && (
        <PhoneCall
          key={phone.id}
          info={phone}
          borrower={borrowers.find((b) => b.borrower_id === phone.borrower_id)}
        />
      )}
      {sample && (
        <div className={WITH_PANE}>
          <Sample chat={sample} />
          <RightPane
            voice={sample.voice}
            sample
            below={<VoiceChart note="A written sample, so there is no graph." />}
          >
            <TicketCard ticket={tickets?.find((t) => t.sample && t.borrower_name === sample.name) ?? null} />
          </RightPane>
        </div>
      )}
      {/* All stay mounted, so looking at someone else does not drop a call. */}
      {borrowers.map((b) => (
        <LiveCall
          key={b.borrower_id}
          borrower={b}
          hidden={open !== b.borrower_id}
          busyWith={busy && busy !== b ? busy.name : null}
          onLive={onLive}
        />
      ))}
    </div>
  );
}
