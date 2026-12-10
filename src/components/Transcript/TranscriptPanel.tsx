'use client';

import { AssistPanel } from '@/components/AssistPanel/AssistPanel';
import { Icon } from '@/components/ui/Icon/Icon';
import { isHandledByAi, isMine } from '@/lib/calls';
import { useSelectedCall } from '@/store/use-selected-call';
import { TranscriptHeader } from './TranscriptHeader';
import { TranscriptMessages } from './TranscriptMessages';
import { WhisperBar } from './WhisperBar';

export function TranscriptPanel() {
  const call = useSelectedCall();
  const mine = isMine(call);

  return (
    <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-card border border-line bg-surface">
      <TranscriptHeader call={call} />

      {mine && (
        <div className="mx-3.5 mt-2.5 flex items-center gap-3 rounded-lg bg-ink px-3.5 py-2.5 text-body text-surface">
          <span className="grid size-6.5 place-items-center rounded-full bg-accent text-ink">
            <Icon name="mic" size={14} />
          </span>
          <span className="flex-1 font-semibold">
            You&apos;re on the call. Ava is muted and drafting suggestions.
          </span>
          <span className="text-xs text-muted-inverse">Customer hears you</span>
        </div>
      )}
      {call.status === 'human' && !mine && (
        <div className="mx-3.5 mt-2.5 rounded-lg bg-accent-soft px-3.5 py-2.5 text-body font-semibold text-accent-ink-deep">
          {call.agent} is on this call. You&apos;re listening in.
        </div>
      )}

      <TranscriptMessages call={call} />

      {isHandledByAi(call) && <WhisperBar key={call.id} callId={call.id} />}
      {mine && <AssistPanel call={call} />}
    </section>
  );
}
