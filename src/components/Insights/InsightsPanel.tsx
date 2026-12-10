'use client';

import { borrowerOf } from '@/lib/desk';
import { useSelectedDeskCall } from '@/store/desk-store';
import { ActionCard } from './ActionCard';
import { BorrowerCard } from './BorrowerCard';
import { NetworkCard } from './NetworkCard';

export function InsightsPanel() {
  const call = useSelectedDeskCall();
  const borrower = borrowerOf(call);

  return (
    <aside className="flex min-h-0 flex-col gap-3 overflow-auto">
      <ActionCard call={call} />
      <NetworkCard call={call} />
      {borrower && <BorrowerCard borrower={borrower} />}
    </aside>
  );
}
