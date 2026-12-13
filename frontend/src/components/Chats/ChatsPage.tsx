'use client';

import { useEffect, useState } from 'react';
import { ChatLine } from '@/components/ui/ChatLine/ChatLine';
import { Tag } from '@/components/ui/Tag/Tag';
import { get } from '@/lib/api';
import { cn } from '@/lib/cn';
import type { Ticket } from '@/lib/tickets';
import { LiveCall } from './LiveCall';
import { RightPane, WITH_PANE } from './RightPane';
import { SAMPLES, type SampleChat } from './samples';
import { TicketCard } from './TicketCard';
import { VoiceChart } from './VoiceChart';

const PANEL = 'rounded-card border border-line bg-surface';
const LIVE = 'live';

const CHATS = [
  ...SAMPLES.map(({ id, name, about }) => ({ id, name, about })),
  { id: LIVE, name: 'Live call', about: 'Talk to the agent yourself' },
];

const SPEAKERS = { agent: 'Ava', borrower: '', system: '' };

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
  const [open, setOpen] = useState(LIVE);
  const [tickets, setTickets] = useState<Ticket[] | null>(null);
  useEffect(() => {
    get<Ticket[] | null>('tickets')
      .then(setTickets)
      .catch(() => {}); // without them, the card says so
  }, []);
  const sample = SAMPLES.find(({ id }) => id === open);

  return (
    <div className="mx-auto grid h-full max-w-350 grid-cols-[14rem_minmax(0,1fr)] grid-rows-[minmax(0,1fr)] gap-3">
      <nav aria-label="Chats" className={cn(PANEL, 'flex flex-col gap-1 overflow-y-auto p-2')}>
        {CHATS.map(({ id, name, about }) => (
          <button
            key={id}
            type="button"
            aria-current={id === open || undefined}
            onClick={() => setOpen(id)}
            className={cn(
              'flex items-start gap-2 rounded-control p-2.5 text-left leading-tight',
              id === open ? 'bg-accent-soft' : 'hover:bg-surface-sunken',
            )}
          >
            <span className="mr-auto min-w-0">
              <span className="block truncate text-body font-bold">{name}</span>
              <span className="text-2xs text-muted">{about}</span>
            </span>
            {id === LIVE ? <Tag tone="accent">Live</Tag> : <Tag>Sample</Tag>}
          </button>
        ))}
      </nav>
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
      {/* Stays mounted, so opening a sample does not drop the call. */}
      <LiveCall hidden={open !== LIVE} />
    </div>
  );
}
