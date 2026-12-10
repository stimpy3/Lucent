'use client';

import { Avatar, type AvatarTone } from '@/components/ui/Avatar/Avatar';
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
import { cn } from '@/lib/cn';
import { useDesk } from '@/store/desk-store';
import type { DeskCall } from '@/types/desk';

export function CallListItem({ call }: { call: DeskCall }) {
  const selected = useDesk((s) => s.selectedId === call.id);
  const select = useDesk((s) => s.select);

  const status = deskStatus(call);
  const pending = needsPerson(call);
  const avatarTone: AvatarTone = selected ? 'accent' : pending ? 'alert' : 'soft';
  const secondary = selected ? 'text-muted-inverse' : 'text-muted';

  return (
    <button
      type="button"
      onClick={() => select(call.id)}
      className={cn(
        'flex flex-none flex-col gap-2 rounded-lg border px-3 py-2.5 text-left',
        selected ? 'border-ink bg-ink text-surface' : pending ? 'border-alert' : 'border-line',
        call.status === 'ended' && 'opacity-50',
      )}
    >
      <div className="flex w-full items-center gap-2.5">
        <Avatar tone={avatarTone}>{callerInitials(call)}</Avatar>
        <div className="min-w-0 flex-1 leading-tight">
          <div className="text-body font-bold">{callerName(call)}</div>
          <div className={cn('truncate text-xs', secondary)}>{call.title}</div>
        </div>
        <span className={cn('font-mono text-2xs', secondary)}>{clock(elapsed(call))}</span>
      </div>
      <div className="flex w-full flex-wrap items-center gap-1.5">
        <Tag tone={status.tone}>{status.label}</Tag>
        {call.state && <StateTag state={call.state} />}
        {call.latched && <Tag tone="ink">Locked</Tag>}
        {hasPressuringTone(call) && <Tag tone="alert">Tone</Tag>}
        {
          <span className={cn('ml-auto text-2xs font-semibold', secondary)}>
            {call.source === 'replay' ? 'scripted' : 'live'}
          </span>
        }
      </div>
    </button>
  );
}
