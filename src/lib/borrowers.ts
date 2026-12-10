import type { Borrower } from '@/data/borrowers';
import type { DeskCall } from '@/types/desk';

/**
 * Vulnerable: recorded earlier, or locked to a person on any call today. `flagged` remembers locks
 * from calls no longer in the list.
 */
export function isVulnerable(borrower: Borrower, calls: DeskCall[], flagged: string[]) {
  return (
    borrower.vulnerable ||
    flagged.includes(borrower.id) ||
    calls.some((c) => c.borrowerId === borrower.id && c.latched)
  );
}
