'use client';

import { AssistPanel } from '@/components/AssistPanel/AssistPanel';
import { Banner } from '@/components/ui/Banner/Banner';
import { CURRENT_AGENT } from '@/config';
import { clock, hasPressuringTone, isBotHandled, notedFlags } from '@/lib/desk';
import { useSelectedDeskCall } from '@/store/desk-store';
import { LiveControls } from './LiveControls';
import { TranscriptHeader } from './TranscriptHeader';
import { TranscriptMessages } from './TranscriptMessages';
import { TurnTimeline } from './TurnTimeline';
import { WhisperBar } from './WhisperBar';

export function TranscriptPanel() {
  const call = useSelectedDeskCall();
  const isLive = call.source === 'live';
  const mine = call.status === 'human' && call.agent === CURRENT_AGENT.name;

  return (
    <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-card border border-line bg-surface">
      <TranscriptHeader call={call} />

      {call.latchedAt !== null && (
        <div className="mx-3.5 mt-2.5">
          <Banner tone="alert" icon="alert">
            Locked to a person at {clock(call.latchedAt)}: {call.reason}. No pressure for the rest of this
            call.
          </Banner>
        </div>
      )}
      {notedFlags(call).map((flag) => (
        <div key={flag.label} className="mx-3.5 mt-2.5">
          <Banner tone="accent">
            {flag.label} at {clock(flag.at)}. Noted: no pressure at that point, the call is not locked for it.
          </Banner>
        </div>
      ))}
      {hasPressuringTone(call) && (
        <div className="mx-3.5 mt-2.5">
          <Banner tone="alert" icon="alert" note="Scripted: not detected by a model">
            Collector tone flagged as pressuring.
          </Banner>
        </div>
      )}
      {mine && (
        <div className="mx-3.5 mt-2.5">
          <Banner tone="ink" icon="mic" note="Borrower hears you">
            You&apos;re on the call.{!isLive && ' Ava is muted.'}
          </Banner>
        </div>
      )}
      {call.status === 'human' && !mine && (
        <div className="mx-3.5 mt-2.5">
          <Banner tone="accent">{call.agent} is on this call. You&apos;re listening in.</Banner>
        </div>
      )}

      {/* Always mounted, so its audio keeps playing while you look at another call. */}
      <LiveControls hidden={!isLive} />
      {isLive ? <TurnTimeline call={call} /> : <TranscriptMessages call={call} />}

      {!isLive && isBotHandled(call) && <WhisperBar key={call.id} callId={call.id} />}
      {mine && <AssistPanel call={call} />}
    </section>
  );
}
