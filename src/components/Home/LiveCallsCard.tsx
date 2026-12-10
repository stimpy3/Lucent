'use client';

import { Card, CardAction, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { isLive } from '@/lib/calls';
import { useCallCenter } from '@/store/call-center-store';
import { LIVE_CALL_COLUMNS, LiveCallRow } from './LiveCallRow';

export function LiveCallsCard() {
  const calls = useCallCenter((s) => s.calls);
  const live = calls.filter(isLive).sort((a, b) => b.escalation - a.escalation);

  return (
    <Card>
      <CardHeader icon="phone" title="Live calls" subtitle="Sorted by escalation index">
        <CardAction href="/console">Open console</CardAction>
      </CardHeader>
      <CardBody className="gap-0 px-1.5 pt-2 pb-1.5">
        <div className={`${LIVE_CALL_COLUMNS} px-2.5 py-1.5 text-2xs font-bold text-muted`}>
          <span>Customer</span>
          <span>Handler</span>
          <span>Escalation</span>
          <span className="text-right">Time</span>
        </div>
        {live.map((call) => (
          <LiveCallRow key={call.id} call={call} />
        ))}
      </CardBody>
    </Card>
  );
}
