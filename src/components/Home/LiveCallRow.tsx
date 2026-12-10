'use client';

import Link from 'next/link';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Meter } from '@/components/ui/Meter/Meter';
import { Tag } from '@/components/ui/Tag/Tag';
import { CUSTOMERS } from '@/data/customers';
import { callStatus } from '@/lib/calls';
import { formatDuration } from '@/lib/format';
import { useCallCenter } from '@/store/call-center-store';
import type { Call } from '@/types';

export const LIVE_CALL_COLUMNS = 'grid grid-cols-[minmax(0,1.6fr)_8rem_minmax(0,1fr)_4rem] gap-3.5';

export function LiveCallRow({ call }: { call: Call }) {
  const selectCall = useCallCenter((s) => s.selectCall);
  const customer = CUSTOMERS[call.customerId];
  const status = callStatus(call);

  return (
    <Link
      href="/console"
      onClick={() => selectCall(call.id)}
      className={`${LIVE_CALL_COLUMNS} items-center rounded-lg px-2.5 py-2 hover:bg-surface-sunken`}
    >
      <div className="flex min-w-0 items-center gap-2.5">
        <Avatar size="md" tone={call.status === 'pending' ? 'alert' : 'soft'}>
          {customer.initials}
        </Avatar>
        <div className="min-w-0 leading-tight">
          <div className="text-sm font-bold">{customer.name}</div>
          <div className="truncate text-xs text-muted">{call.topic}</div>
        </div>
      </div>
      <div>
        <Tag tone={status.tone}>{status.label}</Tag>
      </div>
      <Meter value={call.escalation} showThreshold />
      <span className="text-right font-mono text-xs text-muted">{formatDuration(call.durationSeconds)}</span>
    </Link>
  );
}
