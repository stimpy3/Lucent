'use client';

import Link from 'next/link';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import {
  callerInitials,
  callerName,
  clock,
  deskStatus,
  elapsed,
  hasPressuringTone,
  needsPerson,
} from '@/lib/desk';
import { useDesk } from '@/store/desk-store';
import type { DeskCall } from '@/types/desk';

export const LIVE_CALL_COLUMNS = 'grid grid-cols-[minmax(0,1.6fr)_9rem_minmax(0,1fr)_4rem] gap-3.5';

export function LiveCallRow({ call }: { call: DeskCall }) {
  const select = useDesk((s) => s.select);
  const status = deskStatus(call);

  return (
    <Link
      href="/console"
      onClick={() => select(call.id)}
      className={`${LIVE_CALL_COLUMNS} items-center rounded-lg px-2.5 py-2 hover:bg-surface-sunken`}
    >
      <div className="flex min-w-0 items-center gap-2.5">
        <Avatar size="md" tone={needsPerson(call) ? 'alert' : 'soft'}>
          {callerInitials(call)}
        </Avatar>
        <div className="min-w-0 leading-tight">
          <div className="text-sm font-bold">{callerName(call)}</div>
          <div className="truncate text-xs text-muted">
            {call.title}
            {call.source === 'replay' && ' · scripted'}
          </div>
        </div>
      </div>
      <div>
        <Tag tone={status.tone}>{status.label}</Tag>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {call.state && <StateTag state={call.state} />}
        {call.latched && <Tag tone="ink">Locked</Tag>}
        {hasPressuringTone(call) && <Tag tone="alert">Tone: pressuring</Tag>}
      </div>
      <span className="text-right font-mono text-xs text-muted">{clock(elapsed(call))}</span>
    </Link>
  );
}
