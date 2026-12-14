import type { TagTone } from '@/components/ui/Tag/Tag';
import type { State } from '@/types/desk';

/** Seconds heard per state and, on a promise to pay, the voice-only score (backend/lucent/credibility.py). */
export interface VoiceReport {
  heard?: Record<string, number>;
  credibility?: { score: number | null; reasons: string[] } | null;
  /** A promise that may have been given up on rather than meant. */
  possibly_resigned?: boolean;
  broken_promises?: number;
}

/** What a call ended in, as the backend sends it. */
export interface Ticket {
  number: number;
  borrower_name: string;
  label: string;
  /** What happens now, and who does it. */
  next: string;
  amount: number;
  close_by: string;
  status: 'open' | 'needs person' | 'closed';
  /** The borrower's, as heard. */
  words: string;
  state: State | null;
  sample: boolean;
  /** False when the call updated a ticket that was already open. */
  new?: boolean;
  report?: VoiceReport | null;
}

/** A ticket on the Tickets page. */
export interface TicketWithHistory extends Ticket {
  events: {
    at: string;
    what: 'made' | 'updated' | 'closed';
    words: string;
    close_by: string;
    /** Why the call was handed to a person, if it was. */
    reason: string | null;
    report?: VoiceReport | null;
  }[];
}

export const GROUPS = [
  { id: 'person', label: 'Needs a person', tone: 'alert' },
  { id: 'overdue', label: 'Overdue', tone: 'ink' },
  { id: 'today', label: 'Due today', tone: 'accent' },
  { id: 'upcoming', label: 'Upcoming', tone: 'neutral' },
  { id: 'closed', label: 'Closed', tone: 'outline' },
] as const satisfies { id: string; label: string; tone: TagTone }[];

export const isLate = ({ status, close_by }: Ticket) =>
  status !== 'closed' && new Date(close_by).getTime() < Date.now();

/** Every ticket is in exactly one group. One that needs a person stays there even when it is late. */
export function groupOf(ticket: Ticket) {
  const id =
    ticket.status === 'needs person'
      ? 'person'
      : ticket.status === 'closed'
        ? 'closed'
        : isLate(ticket)
          ? 'overdue'
          : new Date(ticket.close_by).toDateString() === new Date().toDateString()
            ? 'today'
            : 'upcoming';
  return GROUPS.find((group) => group.id === id)!;
}

/** "Fri, 18 Dec, 11:59 pm" */
export const day = (iso: string) =>
  new Date(iso).toLocaleString('en-IN', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit',
  });
