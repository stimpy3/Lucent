'use client';

import { useCallback, useEffect, useState } from 'react';
import { Icon } from '@/components/ui/Icon/Icon';
import { SegmentedControl } from '@/components/ui/SegmentedControl/SegmentedControl';
import { get, post } from '@/lib/api';
import { cn } from '@/lib/cn';
import { GROUPS, groupOf, type TicketWithHistory } from '@/lib/tickets';
import { TicketBoard } from './TicketBoard';
import { TicketDetail } from './TicketDetail';
import { TicketTable } from './TicketTable';

const STOPPED = 'No tickets: the database is not running. Start it with docker compose up -d.';

type View = 'table' | 'board';
type Group = (typeof GROUPS)[number]['id'];
const VIEWS: { id: View; label: string }[] = [
  { id: 'table', label: 'Table' },
  { id: 'board', label: 'Board' },
];

/** Every ticket, and the chosen one's details beside them. */
export function TicketsPage() {
  const [tickets, setTickets] = useState<TicketWithHistory[]>([]);
  const [view, setView] = useState<View>('table');
  const [chosen, setChosen] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  /** Only this group is listed. */
  const [group, setGroup] = useState<Group | null>(null);
  const [search, setSearch] = useState('');

  const load = useCallback(
    () =>
      get<TicketWithHistory[] | null>('tickets')
        .then(
          (all) => {
            setTickets(all ?? []);
            setMessage(
              all === null ? STOPPED : all.length ? null : 'No tickets yet. Every live call ends in one.',
            );
          },
          (e: Error) => setMessage(e.message),
        )
        .finally(() => setLoading(false)),
    [],
  );
  // Again on coming back to the tab: a call may have ended meanwhile.
  useEffect(() => {
    void load();
    window.addEventListener('focus', load);
    return () => window.removeEventListener('focus', load);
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
  const wanted = search.trim().toLowerCase();
  const found = sorted.filter(
    (t) => !wanted || `${t.number} ${t.borrower_name} ${t.label}`.toLowerCase().includes(wanted),
  );
  const listed = found.filter((t) => !group || groupOf(t).id === group);
  const List = view === 'table' ? TicketTable : TicketBoard;
  const ticket = tickets.find((t) => t.number === chosen);

  /** Up and down move through the list, Escape hides the details. */
  const keys = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape') return setChosen(null);
    const step = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0;
    if (!step || !listed.length || (e.target as HTMLElement).tagName === 'INPUT') return;
    e.preventDefault();
    const at = listed.findIndex((t) => t.number === chosen);
    const next = listed[at < 0 ? 0 : Math.min(listed.length - 1, Math.max(0, at + step))].number;
    setChosen(next);
    document.querySelector<HTMLElement>(`[data-ticket="${next}"]`)?.focus();
  };

  return (
    <div
      onKeyDown={keys}
      className={cn(
        'mx-auto grid h-full max-w-350 grid-rows-[minmax(0,1fr)] gap-3',
        ticket && 'grid-cols-[minmax(0,1fr)_23.75rem]',
      )}
    >
      <section className="flex min-h-0 flex-col gap-3 rounded-card bg-surface p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="mr-auto leading-tight">
            <h1 className="text-title font-extrabold tracking-tight">Tickets</h1>
            <p className="text-xs text-muted">What each call ended in, the soonest to close first.</p>
          </div>
          <label className="flex items-center gap-1.5 rounded-full border border-transparent bg-surface-sunken px-3.5 py-2 focus-within:border-accent-strong focus-within:ring-2 focus-within:ring-accent-soft">
            <Icon name="search" size={14} className="text-muted" />
            <input
              type="search"
              aria-label="Search tickets"
              placeholder="Name, number or type"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-40 bg-transparent text-xs outline-none"
            />
          </label>
          <SegmentedControl label="View" options={VIEWS} value={view} onChange={setView} />
        </div>

        {/* How many are in each group; a click lists only that one. */}
        <div role="group" aria-label="Show one group" className="grid grid-cols-5 gap-2">
          {GROUPS.map(({ id, label }) => {
            const count = found.filter((t) => groupOf(t).id === id).length;
            const on = group === id;
            return (
              <button
                key={id}
                type="button"
                aria-pressed={on}
                onClick={() => setGroup(on ? null : id)}
                className={cn(
                  'rounded-card px-4 py-3 text-left leading-tight',
                  on ? 'bg-accent text-accent-ink-deep' : 'bg-surface-soft hover:bg-surface-sunken',
                )}
              >
                <span
                  className={cn('block text-figure-sm font-extrabold tracking-tight', !count && 'opacity-40')}
                >
                  {loading ? '–' : count}
                </span>
                <span className={cn('text-xs font-bold', !on && 'text-muted')}>{label}</span>
              </button>
            );
          })}
        </div>

        {message && (
          <p role="status" className="rounded-control bg-surface-sunken px-3 py-2 text-xs font-semibold">
            {message}
          </p>
        )}
        {loading && (
          <div aria-label="Loading tickets" className="flex animate-pulse flex-col gap-2">
            {[0, 1, 2, 3].map((i) => (
              <div key={i} className="h-9 rounded-control bg-surface-sunken" />
            ))}
          </div>
        )}
        {listed.length > 0 && <List tickets={listed} chosen={chosen} onChoose={setChosen} />}
        {sorted.length > 0 && !listed.length && (
          <p className="text-xs text-muted">
            Nothing matches.{' '}
            <button
              type="button"
              className="font-bold text-accent-text underline"
              onClick={() => {
                setSearch('');
                setGroup(null);
              }}
            >
              Show every ticket
            </button>
          </p>
        )}
      </section>
      {ticket && (
        <TicketDetail
          key={ticket.number}
          ticket={ticket}
          onClose={() => close(ticket.number)}
          onHide={() => setChosen(null)}
        />
      )}
    </div>
  );
}
