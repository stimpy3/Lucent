'use client';

import { Avatar } from '@/components/ui/Avatar/Avatar';
import { CURRENT_AGENT } from '@/config';
import { useDesk } from '@/store/desk-store';

/** The signed-in specialist's availability. */
export function ShiftStatus() {
  const myCallId = useDesk(
    (s) => s.calls.find((c) => c.status === 'human' && c.agent === CURRENT_AGENT.name)?.id,
  );

  return (
    <>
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
