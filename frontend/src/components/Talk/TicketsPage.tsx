'use client';

import Link from 'next/link';
import { useCallback, useEffect, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { Tag } from '@/components/ui/Tag/Tag';
import { LIVE_API } from '@/lib/sources/live';

interface Ticket {
  number: number;
  borrower_name: string;
  label: string;
  /** What happens now. */
  next: string;
  amount: number;
  close_by: string;
  status: 'open' | 'needs person' | 'closed';
  events: {
    at: string;
    words: string;
    report: {
      outcome?: string;
      lock?: string | null;
      evading?: string[];
      voice_states?: (string | null)[];
      heard?: Record<string, number>;
      credibility?: { score: number | null; reasons: string[] } | null;
      broken_promises?: number;
    } | null;
  }[];
}

const when = (iso: string) =>
  new Date(iso).toLocaleString('en-IN', {
    day: 'numeric',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit',
  });

/** The latch's reason for locking, in plain words. */
function why(lock: string) {
  if (lock.includes('crying')) return 'Crying was detected';
  if (lock.startsWith('distress')) return 'Sounded distressed or unclear';
  if (lock.startsWith('poor audio')) return 'The line was too poor to hear';
  if (lock.includes('request') || lock.startsWith('asked')) return 'Asked for a person';
  return lock;
}

/** Needs a person first, then the soonest due; closed ones last. */
const rank = (t: Ticket) => (t.status === 'needs person' ? 0 : t.status === 'open' ? 1 : 2);

/** Every saved call's ticket, with what the call came to. */
export function TicketsPage() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [message, setMessage] = useState<string | null>('Loading…');

  const load = useCallback(
    () =>
      fetch(`${LIVE_API}/tickets`)
        .then(async (r) => {
          if (!r.ok) throw new Error('The backend is not running.');
          const all = (await r.json()) as Ticket[] | null;
          setTickets(all ?? []);
          setMessage(
            all === null
              ? 'Nothing is being saved: start the database, then restart the backend.'
              : all.length
                ? null
                : 'No tickets yet. Every saved call leaves one.',
          );
        })
        .catch((e: Error) => setMessage(e.message)),
    [],
  );
  useEffect(() => {
    void load();
  }, [load]);

  const close = (number: number) =>
    fetch(`${LIVE_API}/tickets/${number}/close`, { method: 'POST' }).then(load);

  return (
    <main className="mx-auto flex h-full w-full max-w-250 flex-col gap-3 overflow-y-auto py-3">
      <header className="flex items-baseline justify-between">
        <h1 className="text-lg font-extrabold">Tickets</h1>
        <Link href="/talk" className="text-xs font-semibold underline">
          Back to the call
        </Link>
      </header>
      {message && <p className="text-xs font-semibold text-muted">{message}</p>}
      {[...tickets]
        .sort((a, b) => rank(a) - rank(b))
        .map((t) => {
          const last = t.events.at(-1);
          return (
            <article key={t.number} className="rounded-card border border-line bg-surface p-3 text-xs">
              <p className="flex flex-wrap items-center gap-2">
                <span className="font-mono">#{t.number}</span>
                <span className="text-sm font-bold">{t.borrower_name}</span>
                <span>₹{t.amount.toLocaleString('en-IN')}</span>
                <Tag>{t.label}</Tag>
                {t.status !== 'open' && (
                  <Tag tone={t.status === 'closed' ? 'outline' : 'alert'}>{t.status}</Tag>
                )}
                <span className="mr-auto text-muted">
                  due {when(t.close_by)} · {t.next}
                </span>
                {t.status !== 'closed' && (
                  <Button size="sm" variant="outline" onClick={() => void close(t.number)}>
                    Close
                  </Button>
                )}
              </p>
              {last && (
                <p className="mt-1 text-muted">
                  {when(last.at)}
                  {last.report?.lock ? (
                    <b className="text-alert-ink"> · {why(last.report.lock)}</b>
                  ) : (
                    last.report?.outcome && ` · ${last.report.outcome}`
                  )}
                  {!!last.report?.evading?.length && ` · dodged ${last.report.evading.length} times`}
                  {!!last.report?.voice_states?.length &&
                    ` · sounded ${last.report.voice_states.map((s) => s ?? 'unsure').join(', ')}`}
                  {last.words && ` · “${last.words}”`}
                </p>
              )}
              {last?.report?.credibility && (
                <p className="mt-1">
                  <b>Credibility {last.report.credibility.score?.toFixed(2) ?? 'not scored'}</b>
                  <span className="text-muted"> · {last.report.credibility.reasons.join('; ')}</span>
                  {!!last.report.broken_promises && (
                    <span className="text-muted"> · on record: {last.report.broken_promises} broken promises</span>
                  )}
                </p>
              )}
              {Object.keys(last?.report?.heard ?? {}).length > 0 && (
                <p className="mt-1 text-muted">
                  Heard:{' '}
                  {Object.entries(last?.report?.heard ?? {})
                    .map(([state, seconds]) => `${state} ${seconds} s`)
                    .join(', ')}
                </p>
              )}
            </article>
          );
        })}
    </main>
  );
}
