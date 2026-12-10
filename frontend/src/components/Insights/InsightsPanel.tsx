'use client';

import { borrowerOf } from '@/lib/desk';
import { useSelectedDeskCall } from '@/store/desk-store';
import { ActionCard } from './ActionCard';
import { AffectCard } from './AffectCard';
import { BorrowerCard } from './BorrowerCard';
import { LatencyCard } from './LatencyCard';
import { NetworkCard } from './NetworkCard';
import { StateCard } from './StateCard';
import { TurnsCard } from './TurnsCard';

export function InsightsPanel() {
  const call = useSelectedDeskCall();
  const borrower = borrowerOf(call);

  return (
    <aside className="flex min-h-0 flex-col gap-3 overflow-auto">
      <StateCard call={call} />
      <ActionCard call={call} />
      <AffectCard key={call.id} call={call} />
      <LatencyCard call={call} />
      {/* The live line lists its turns in the centre column. */}
      {call.source === 'replay' && <TurnsCard call={call} />}
      <NetworkCard call={call} />
      {borrower && <BorrowerCard borrower={borrower} />}
    </aside>
  );
}
