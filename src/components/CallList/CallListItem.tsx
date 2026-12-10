'use client';

import { Avatar, type AvatarTone } from '@/components/ui/Avatar/Avatar';
import { Meter } from '@/components/ui/Meter/Meter';
import { Tag } from '@/components/ui/Tag/Tag';
import { CUSTOMERS } from '@/data/customers';
import { callStatus } from '@/lib/calls';
import { cn } from '@/lib/cn';
import { dominantEmotionLabel } from '@/lib/emotions';
import { formatDuration } from '@/lib/format';
import { useCallCenter } from '@/store/call-center-store';
import type { Call } from '@/types';

export function CallListItem({ call }: { call: Call }) {
  const selected = useCallCenter((s) => s.selectedCallId === call.id);
  const selectCall = useCallCenter((s) => s.selectCall);

  const customer = CUSTOMERS[call.customerId];
  const status = callStatus(call);
  const pending = call.status === 'pending';
  const avatarTone: AvatarTone = selected ? 'accent' : pending ? 'alert' : 'soft';
  const secondary = selected ? 'text-muted-inverse' : 'text-muted';

  return (
    <button
      type="button"
      onClick={() => selectCall(call.id)}
      className={cn(
        'flex flex-none flex-col gap-2 rounded-lg border px-3 py-2.5 text-left',
        selected ? 'border-ink bg-ink text-surface' : pending ? 'border-alert' : 'border-line',
        call.status === 'ended' && 'opacity-50',
      )}
    >
      <div className="flex w-full items-center gap-2.5">
        <Avatar tone={avatarTone}>{customer.initials}</Avatar>
        <div className="min-w-0 flex-1 leading-tight">
          <div className="text-body font-bold">{customer.name}</div>
          <div className={cn('truncate text-xs', secondary)}>{call.topic}</div>
        </div>
        <span className={cn('font-mono text-2xs', secondary)}>{formatDuration(call.durationSeconds)}</span>
      </div>
      <Meter value={call.escalation} size="xs" />
      <div className="flex w-full items-center gap-2">
        <Tag tone={status.tone}>{status.label}</Tag>
        <span className={cn('ml-auto text-2xs font-semibold whitespace-nowrap', secondary)}>
          {dominantEmotionLabel(call.readings)}
        </span>
      </div>
    </button>
  );
}
