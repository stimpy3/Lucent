'use client';

import { Avatar } from '@/components/ui/Avatar/Avatar';
import { CURRENT_AGENT } from '@/config';
import { isOnTheLine } from '@/lib/desk';
import { useDesk } from '@/store/desk-store';

/** Live-call count and the signed-in specialist's availability. */
export function ShiftStatus() {
  const liveCount = useDesk((s) => s.calls.filter(isOnTheLine).length);
  const myCallId = useDesk(
    (s) => s.calls.find((c) => c.status === 'human' && c.agent === CURRENT_AGENT.name)?.id,
  );

  return (
    <>
      <div className="flex h-9.5 items-center gap-2 rounded-lg border border-line bg-surface px-3 text-body font-semibold whitespace-nowrap">
        <span className="size-2 rounded-full bg-accent ring-3 ring-accent-soft" />
        {liveCount} live
      </div>
      <div className="flex h-9.5 items-center gap-2.5 rounded-full bg-ink pr-1.5 pl-1 text-surface">
        <Avatar tone="accent">{CURRENT_AGENT.initials}</Avatar>
        <div className="flex flex-col pr-2 leading-tight">
          <span className="text-xs font-bold">{CURRENT_AGENT.name}</span>
          <span className="text-2xs whitespace-nowrap text-muted-inverse">
            {myCallId ? `On call · ${myCallId}` : 'Available'}
          </span>
        </div>
      </div>
    </>
  );
}
