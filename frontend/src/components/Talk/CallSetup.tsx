'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Dropdown } from '@/components/ui/Dropdown/Dropdown';
import { Icon } from '@/components/ui/Icon/Icon';
import { Tag } from '@/components/ui/Tag/Tag';
import { API } from '@/config';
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
    fetch(`${API}/borrowers`)
      .then((r) => (r.ok ? r.json() : []))
      .then(setBorrowers)
      .catch(() => {}); // the demo customer still works
  }, []);

  const people = borrowers.map((b) => ({ ...b, id: b.borrower_id }));
  const chosen = people.find((b) => b.id === borrower) ?? people[0];
  /** The first one is chosen until another is picked. */
  useEffect(() => {
    if (!borrower && borrowers.length) onBorrower(borrowers[0].borrower_id);
  }, [borrower, borrowers, onBorrower]);

  return (
    <section
      className="flex flex-col gap-3 rounded-card bg-accent p-3.5 text-accent-ink-deep"
      aria-label="Call setup"
    >
      <div className="flex flex-wrap items-stretch gap-1.5">
        <Dropdown
          label="Who Ava calls"
          className="min-w-32 flex-1"
          items={people}
          value={borrower}
          onChange={onBorrower}
          disabled={running}
          show={(b) => <span className="truncate text-sm font-bold">{b?.name ?? 'Loading borrowers'}</span>}
          row={(b) => <Person b={b} />}
        />
        {/* Both languages stay in view; the filled one is the one in use. A click anywhere switches. */}
        <button
          type="button"
          role="switch"
          aria-checked={lang === 'en'}
          aria-label="English (off means Hindi)"
          onClick={() => onLang(lang === 'hi' ? 'en' : 'hi')}
          className="relative grid grid-cols-2 items-center rounded-full bg-surface p-0.75 text-xs font-bold"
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
          disabled={!running && !chosen}
          className={cn(
            'inline-flex items-center justify-center gap-2 rounded-full px-5 py-2 text-sm font-extrabold disabled:opacity-50',
            running
              ? 'bg-surface text-distressed-ink hover:bg-distressed-soft'
              : 'bg-ink text-surface enabled:hover:bg-ink-hover',
          )}
        >
          <Icon name={running ? 'x' : 'phone'} />
          {running ? 'End' : 'Call'}
        </button>
      </div>

      <div className="flex min-h-11 flex-wrap items-end gap-x-3 gap-y-1 px-1">
        {chosen && (
          <>
            <p className="text-figure-sm leading-none font-extrabold tracking-tight">
              {money(chosen.overdue)}
            </p>
            <p className="text-xs leading-tight font-semibold">
              {chosen.loan_type} · {chosen.days_late ? `${chosen.days_late} days late` : 'just due'}
              {!chosen.traits.includes('vulnerable') && (
                <span className="block">latest date {chosen.traits.includes('unlikely') ? 5 : 10} days</span>
              )}
            </p>
            {chosen.traits.map((trait) => (
              <Tag key={trait}>{TRAITS[trait] ?? trait}</Tag>
            ))}
          </>
        )}
        <Link
          href="/tickets"
          className="ml-auto inline-flex items-center gap-1 rounded-full bg-surface/60 px-3 py-1.5 text-xs font-bold hover:bg-surface"
        >
          <Icon name="inbox" size={14} /> Tickets
        </Link>
      </div>
    </section>
  );
}
