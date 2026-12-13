'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Dropdown } from '@/components/ui/Dropdown/Dropdown';
import { Icon } from '@/components/ui/Icon/Icon';
import { Tag } from '@/components/ui/Tag/Tag';
import { LIVE_API } from '@/lib/sources/live';
import { cn } from '@/lib/cn';

export type Lang = 'hi' | 'en';

interface Borrower {
  borrower_id: string;
  name: string;
  loan_type: string;
  overdue: number;
  days_late: number;
  traits: string[];
}

const TRAITS: Record<string, string> = {
  unlikely: 'Unlikely to pay on time',
};

/** backend/customers.json and profiles.UNLIKELY_LATEST_DAYS. */
const DEMO: Borrower = {
  borrower_id: '',
  name: 'Demo customer',
  loan_type: 'loan',
  overdue: 5000,
  days_late: 0,
  traits: [],
};

const money = (n: number) => `₹${n.toLocaleString('en-IN')}`;
const initials = (name: string) =>
  name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .toUpperCase();

function Person({ b }: { b: Borrower }) {
  return (
    <span className="flex items-center gap-2">
      <Avatar size="sm">{initials(b.name)}</Avatar>
      <span>
        <span className="block text-sm font-bold">{b.name}</span>
        <span className="block text-2xs text-muted">
          {b.loan_type} · {money(b.overdue)}
        </span>
      </span>
    </span>
  );
}

/** The slim bar above a Talk call: who Ava rings, in which language, and the call buttons. */
export function CallSetup({
  borrower,
  onBorrower,
  lang,
  onLang,
  running,
  onStart,
  onStop,
}: {
  borrower: string;
  onBorrower: (id: string) => void;
  lang: Lang;
  onLang: (lang: Lang) => void;
  running: boolean;
  onStart: () => void;
  onStop: () => void;
}) {
  const [borrowers, setBorrowers] = useState<Borrower[]>([]);
  useEffect(() => {
    fetch(`${LIVE_API}/borrowers`)
      .then((r) => (r.ok ? r.json() : []))
      .then(setBorrowers)
      .catch(() => {}); // the demo customer still works
  }, []);

  const people = [DEMO, ...borrowers].map((b) => ({ ...b, id: b.borrower_id }));
  const chosen = people.find((b) => b.id === borrower) ?? people[0];

  /** The number of their open ticket that needs a person: Ava does not call them. Read again after a call. */
  const [ticket, setTicket] = useState<number | null>(null);
  useEffect(() => {
    if (running) return;
    fetch(`${LIVE_API}/tickets`)
      .then((r) => (r.ok ? r.json() : null))
      .then((all: { number: number; borrower_name: string; status: string }[] | null) => {
        const open = all?.find((t) => t.borrower_name === chosen.name && t.status === 'needs person');
        setTicket(open?.number ?? null);
      })
      .catch(() => {}); // the backend refuses the call anyway
  }, [chosen.name, running]);
  const blocked = !running && ticket !== null;

  return (
    <section className="flex flex-col gap-2" aria-label="Call setup">
      <div className="flex flex-wrap items-stretch gap-1.5 rounded-card border border-line bg-surface p-1.5 shadow-sm">
        <Dropdown
          label="Who Ava calls"
          className="min-w-40 flex-1"
          items={people}
          value={borrower}
          onChange={onBorrower}
          disabled={running}
          show={(b) => <span className="truncate text-sm font-bold">{b.name}</span>}
          row={(b) => <Person b={b} />}
        />
        {/* Both languages stay in view; the filled one is the one in use. A click anywhere switches. */}
        <button
          type="button"
          role="switch"
          aria-checked={lang === 'en'}
          aria-label="English (off means Hindi)"
          onClick={() => onLang(lang === 'hi' ? 'en' : 'hi')}
          className="relative grid grid-cols-2 items-center rounded-full border border-line bg-track p-0.75 text-xs font-bold"
        >
          <span
            aria-hidden="true"
            className={cn(
              'absolute inset-y-0.75 left-0.75 w-[calc(50%-0.1875rem)] rounded-full bg-ink shadow-sm transition-transform motion-reduce:transition-none',
              lang === 'en' && 'translate-x-full',
            )}
          />
          {(['hi', 'en'] as const).map((id) => (
            <span
              key={id}
              className={cn('relative px-2.5 text-center', lang === id ? 'text-surface' : 'text-muted')}
            >
              {id === 'hi' ? 'Hindi' : 'English'}
            </span>
          ))}
        </button>
        <button
          type="button"
          onClick={running ? onStop : onStart}
          disabled={blocked}
          className={cn(
            'inline-flex items-center justify-center gap-2 rounded-control px-4 text-sm font-extrabold disabled:opacity-50',
            running
              ? 'bg-ink text-surface hover:bg-ink-hover'
              : 'bg-accent text-accent-ink-deep hover:bg-accent-hover',
          )}
        >
          <Icon name={running ? 'x' : 'phone'} />
          {running ? 'End' : 'Call'}
        </button>
      </div>

      {blocked && (
        <p className="rounded-card bg-alert-soft px-2.5 py-1.5 text-xs font-semibold text-alert-ink">
          Ticket #{ticket} is open: a person is handling this. Ava will not call until it is closed.
        </p>
      )}

      <p className="flex flex-wrap items-center gap-x-2 gap-y-1 px-1 text-xs text-muted">
        <span>
          <b className="text-ink">{money(chosen.overdue)}</b> {chosen.loan_type}
        </span>
        <span>· {chosen.days_late ? `${chosen.days_late} days late` : 'just due'}</span>
        <span>· latest date {chosen.traits.includes('unlikely') ? 5 : 10} days</span>
        {chosen.traits.map((trait) => (
          <Tag key={trait} tone="accent">
            {TRAITS[trait] ?? trait}
          </Tag>
        ))}
        <Link href="/cases" className="ml-auto inline-flex items-center gap-1 font-bold text-accent-text">
          <Icon name="inbox" size={14} /> Tickets
        </Link>
      </p>
    </section>
  );
}
