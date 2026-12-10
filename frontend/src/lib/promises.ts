import type { TagTone } from '@/components/ui/Tag/Tag';
import { notedFlags } from '@/lib/desk';
import type { DeskCall } from '@/types/desk';
import type { PaymentPromise, PromiseStatus } from '@/types/promise';

/** The demo is set on one day. */
export const TODAY = '2026-12-10';

export const CREDIBILITY_VERDICT = 'not attempted';
export const CREDIBILITY = `Credibility: ${CREDIBILITY_VERDICT}`;

/**
 * A promise from a borrower who is locked to a person, giving up, distressed, suddenly calm after
 * anger, silent after a question or not heard at all is for a person to look at, never a firm promise.
 */
export function statusAtCapture({
  latched,
  state,
  records = [],
}: Pick<DeskCall, 'latched' | 'state'> & Partial<Pick<DeskCall, 'records'>>): PromiseStatus {
  const doubtful = state === null || state === 'resigned' || state === 'distressed';
  const firm = !latched && !doubtful && notedFlags({ records }).length === 0;
  return firm ? 'open' : 'needs human';
}

export type PromiseGroup = 'human' | 'overdue' | 'today' | 'upcoming' | 'closed';

export const PROMISE_GROUPS: { id: PromiseGroup; label: string; tone: TagTone }[] = [
  { id: 'human', label: 'Needs human', tone: 'alert' },
  { id: 'overdue', label: 'Overdue', tone: 'ink' },
  { id: 'today', label: 'Due today', tone: 'accent' },
  { id: 'upcoming', label: 'Upcoming', tone: 'neutral' },
  { id: 'closed', label: 'Kept or broken', tone: 'neutral' },
];

export function groupOf({ status, due }: PaymentPromise): PromiseGroup {
  if (status === 'needs human') return 'human';
  if (status !== 'open') return 'closed';
  if (due < TODAY) return 'overdue';
  return due === TODAY ? 'today' : 'upcoming';
}

export const groupInfo = (promise: PaymentPromise) => PROMISE_GROUPS.find((g) => g.id === groupOf(promise))!;

export const isOutstanding = (promise: PaymentPromise) => groupOf(promise) !== 'closed';

/** "2026-12-14" → "14 Dec" */
export const shortDate = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  });
