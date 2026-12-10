'use client';

import { AssistPanel } from '@/components/AssistPanel/AssistPanel';
import { Banner } from '@/components/ui/Banner/Banner';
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
        <div className="mx-3.5 mt-2.5">
          <Banner tone="ink" icon="mic" note="Customer hears you">
            You&apos;re on the call. Ava is muted and drafting suggestions.
          </Banner>
        </div>
      )}
      {call.status === 'human' && !mine && (
        <div className="mx-3.5 mt-2.5">
          <Banner tone="accent">{call.agent} is on this call. You&apos;re listening in.</Banner>
        </div>
      )}

      <TranscriptMessages call={call} />

      {isHandledByAi(call) && <WhisperBar key={call.id} callId={call.id} />}
      {mine && <AssistPanel call={call} />}
    </section>
  );
}
