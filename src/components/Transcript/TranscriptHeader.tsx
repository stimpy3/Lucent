'use client';

import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { Tag } from '@/components/ui/Tag/Tag';
import {
  borrowerOf,
  callerInitials,
  callerName,
  clock,
  deskStatus,
  elapsed,
  isBotHandled,
  isIdleLive,
  isReplay,
} from '@/lib/desk';
import { isFinished } from '@/lib/sources/replay';
import { useDesk } from '@/store/desk-store';
import type { DeskCall } from '@/types/desk';

export function TranscriptHeader({ call }: { call: DeskCall }) {
  const take = useDesk((s) => s.take);
  const replayAgain = useDesk((s) => s.replayAgain);
  const borrower = borrowerOf(call);
  const status = deskStatus(call);

  return (
    <header className="flex flex-wrap items-center gap-x-3.5 gap-y-2 border-b border-line-soft px-4.5 py-3.5">
      <Avatar size="lg" tone="accent">
        {callerInitials(call)}
      </Avatar>
      <div className="min-w-40 flex-1 leading-tight">
        <div className="truncate font-mono text-xs font-semibold text-muted">
          {call.id} · {call.title}
        </div>
        <h1 className="text-xl font-extrabold tracking-tight">{callerName(call)}</h1>
        {borrower?.consent && (
          <p className="text-2xs text-muted">Voice analysed for state, with consent · {borrower.language}</p>
        )}
      </div>
      <Tag tone={status.tone}>{status.label}</Tag>
      <span className="rounded-md border border-line px-2.5 py-1.5 font-mono text-sm">
        {clock(elapsed(call))}
      </span>
      {isReplay(call) && isFinished(call) && (
        <Button variant="outline" onClick={() => replayAgain(call.id)}>
          Replay again
        </Button>
      )}
      {isBotHandled(call) && !isIdleLive(call) && (
        <Button onClick={() => take(call.id)}>
          <Icon name="phone" size={14} />
          Join call
        </Button>
      )}
    </header>
  );
}
