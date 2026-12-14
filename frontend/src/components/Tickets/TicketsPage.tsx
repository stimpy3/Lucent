'use client';

import { useCallback, useEffect, useState } from 'react';
import { SegmentedControl } from '@/components/ui/SegmentedControl/SegmentedControl';
import { get, post } from '@/lib/api';
import { cn } from '@/lib/cn';
import type { TicketWithHistory } from '@/lib/tickets';
import { TicketBoard } from './TicketBoard';
import { TicketDetail } from './TicketDetail';
import { TicketTable } from './TicketTable';

const STOPPED = 'No tickets: the database is not running. Start it with docker compose up -d.';

type View = 'table' | 'board';
const VIEWS: { id: View; label: string }[] = [
  { id: 'table', label: 'Table' },
  { id: 'board', label: 'Board' },
];

/** Every ticket, and the chosen one's details beside them. */
export function TicketsPage() {
  const [tickets, setTickets] = useState<TicketWithHistory[]>([]);
  const [view, setView] = useState<View>('table');
  const [chosen, setChosen] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>('Loading…');

  const load = useCallback(
    () =>
      get<TicketWithHistory[] | null>('tickets').then(
        (all) => {
          setTickets(all ?? []);
          setMessage(
            all === null ? STOPPED : all.length ? null : 'No tickets yet. Every live call ends in one.',
          );
        },
        (e: Error) => setMessage(e.message),
      ),
    [],
  );
  useEffect(() => {
    void load();
  }, [load]);

  const close = async (number: number) => {
    try {
      await post(`tickets/${number}/close`);
      await load();
    } catch (e) {
      setMessage((e as Error).message);
    }
  };

  // The backend sends the soonest to close first; closed ones go to the end.
  const sorted = [
    ...tickets.filter((t) => t.status !== 'closed'),
    ...tickets.filter((t) => t.status === 'closed'),
  ];
  const List = view === 'table' ? TicketTable : TicketBoard;
  const ticket = tickets.find((t) => t.number === chosen);

  return (
    <div
      className={cn(
        'mx-auto grid h-full max-w-350 grid-rows-[minmax(0,1fr)] gap-3',
        ticket && 'grid-cols-[minmax(0,1fr)_23.75rem]',
      )}
    >
      <section className="flex min-h-0 flex-col gap-3 rounded-card border border-line bg-surface p-3">
        <div className="flex items-center justify-between gap-3">
          <div className="leading-tight">
            <h1 className="text-lg font-extrabold">Tickets</h1>
            <p className="text-xs text-muted">What each call ended in, the soonest to close first.</p>
          </div>
          <SegmentedControl label="View" options={VIEWS} value={view} onChange={setView} />
        </div>
        {message && (
          <p role="status" className="rounded-control bg-surface-sunken px-3 py-2 text-xs font-semibold">
            {message}
          </p>
        )}
        {sorted.length > 0 && <List tickets={sorted} chosen={chosen} onChoose={setChosen} />}
      </section>
      {ticket && (
        <TicketDetail ticket={ticket} onClose={() => close(ticket.number)} onHide={() => setChosen(null)} />
      )}
    </div>
  );
}
