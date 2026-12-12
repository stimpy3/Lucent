import type { State } from '@/types/desk';

/** What a call ended in, as the backend sends it. */
export interface Ticket {
  number: number;
  borrower_name: string;
  label: string;
  /** What happens now, and who does it. */
  next: string;
  amount: string;
  close_by: string;
  status: 'open' | 'needs person' | 'closed';
  /** The borrower's, as heard. */
  words: string;
  state: State | null;
  sample: boolean;
  /** False when the call updated a ticket that was already open. */
  new?: boolean;
}

/** "Fri, 18 Dec, 11:59 pm" */
export const closeBy = ({ close_by }: Ticket) =>
  new Date(close_by).toLocaleString('en-IN', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit',
  });
