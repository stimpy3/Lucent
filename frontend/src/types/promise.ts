import type { State } from './desk';

export type PromiseStatus = 'open' | 'kept' | 'broken' | 'needs human';

/** A borrower saying they will pay. Never treated as certain: its credibility is not assessed. */
export interface PaymentPromise {
  id: string;
  borrowerId: string;
  /** Rupees. */
  amount: number;
  /** ISO date. */
  due: string;
  status: PromiseStatus;
  /** What the borrower said. */
  words: string;
  recordedBy: string;
  /** Where it was said. Second is null for calls before today. */
  callId: string;
  second: number | null;
  /** How the borrower sounded then. */
  state: State | null;
  /** Transcript excerpt as [speaker, text] pairs. */
  excerpt: [string, string][];
}
