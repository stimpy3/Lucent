'use client';

import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { Tag } from '@/components/ui/Tag/Tag';
import { CUSTOMERS } from '@/data/customers';
import { callStatus, isHandledByAi } from '@/lib/calls';
import { formatDuration } from '@/lib/format';
import { useCallCenter } from '@/store/call-center-store';
import type { Call } from '@/types';

export function TranscriptHeader({ call }: { call: Call }) {
  const takeCall = useCallCenter((s) => s.takeCall);
  const customer = CUSTOMERS[call.customerId];
  const status = callStatus(call);

  return (
    <header className="flex items-center gap-3.5 border-b border-line-soft px-4.5 py-3.5">
      <Avatar size="lg" tone="accent">
        {customer.initials}
      </Avatar>
      <div className="min-w-0 flex-1 leading-tight">
        <div className="font-mono text-xs font-semibold text-muted">
          {call.id} · {call.intent}
        </div>
        <h1 className="truncate text-xl font-extrabold tracking-tight">
          {customer.name} <span className="font-medium text-muted">· {call.topic}</span>
        </h1>
      </div>
      <Tag tone={status.tone}>{status.label}</Tag>
      <span className="rounded-md border border-line px-2.5 py-1.5 font-mono text-sm">
        {formatDuration(call.durationSeconds)}
      </span>
      {isHandledByAi(call) && (
        <Button onClick={() => takeCall(call.id)}>
          <Icon name="phone" size={14} />
          Join call
        </Button>
      )}
    </header>
  );
}
