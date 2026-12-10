'use client';

import { StatTile } from '@/components/ui/StatTile/StatTile';
import { isLive } from '@/lib/calls';
import { useCallCenter } from '@/store/call-center-store';

export function KpiGrid() {
  const liveCount = useCallCenter((s) => s.calls.filter(isLive).length);
  const pendingCount = useCallCenter((s) => s.calls.filter((c) => c.status === 'pending').length);
  const ticketCount = useCallCenter((s) => s.tickets.length);
  const overdueCount = useCallCenter((s) => s.tickets.filter((t) => t.group === 'overdue').length);

  return (
    <div className="grid grid-cols-2 gap-3">
      <StatTile
        highlight
        icon="phone"
        label="Live calls"
        value={liveCount}
        detail={`${pendingCount} waiting for a person`}
      />
      <StatTile icon="cpu" label="Resolved by Ava today" value="82%" detail="212 of 258 calls" />
      <StatTile icon="users" label="Handoffs today" value={46} detail="Median 0:38 to a person" />
      <StatTile icon="inbox" label="Open follow-ups" value={ticketCount} detail={`${overdueCount} overdue`} />
    </div>
  );
}
