'use client';

import { Card, CardAction, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { EmptyState } from '@/components/ui/EmptyState/EmptyState';
import { byUrgency, hasPressuringTone, isOnTheLine, needsPerson } from '@/lib/desk';
import { distressNow } from '@/lib/distress';
import { useDesk } from '@/store/desk-store';
import { LIVE_CALL_COLUMNS, LiveCallRow } from './LiveCallRow';

export function LiveCallsCard() {
  const calls = useDesk((s) => s.calls);
  // A flagged call stays listed after it ends, so the flag is not lost.
  const live = calls
    .filter((c) => isOnTheLine(c) || hasPressuringTone(c))
    .sort(
      (a, b) =>
        Number(needsPerson(b)) - Number(needsPerson(a)) ||
        (distressNow(b) ?? -1) - (distressNow(a) ?? -1) ||
        byUrgency(a, b),
    );

  return (
    <Card>
      <CardHeader icon="phone" title="Live calls" subtitle="Those needing a person first, then by escalation">
        <CardAction href="/console">Open console</CardAction>
      </CardHeader>
      <CardBody className="gap-0 px-1.5 pt-2 pb-1.5">
        <div className={`${LIVE_CALL_COLUMNS} px-2.5 py-1.5 text-2xs font-bold text-muted`}>
          <span>Borrower</span>
          <span>Handler</span>
          <span>State</span>
          <span title="The model's distress probability. Past the tick, a second counts towards a handoff.">
            Escalation
          </span>
          <span className="text-right">Time</span>
        </div>
        {live.length === 0 && <EmptyState message="No calls yet. Start them from the console." />}
        {live.map((call) => (
          <LiveCallRow key={call.id} call={call} />
        ))}
      </CardBody>
    </Card>
  );
}
