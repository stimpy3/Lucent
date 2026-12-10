'use client';

import { useRouter } from 'next/navigation';
import { SETTINGS } from '@/config';
import { CUSTOMERS } from '@/data/customers';
import { formatDuration } from '@/lib/format';
import { TICK_MS } from '@/lib/simulation';
import { useCallCenter } from '@/store/call-center-store';
import type { Call } from '@/types';

const BACKUP_SPECIALIST = 'Rosa Lindqvist';

/** Why this call is being handed to a person. */
function handoffReasons(call: Call): string[] {
  const reasons: string[] = [];
  const request = call.script.find((l) => l.asksForHuman);
  if (request) {
    reasons.push(`Customer asked for a person: “${request.text.split('. ').at(-1)}”`);
  }
  if (call.escalation >= SETTINGS.handoffThreshold) {
    reasons.push(
      `Escalation index ${call.escalation.toFixed(2)} crossed the ${SETTINGS.handoffThreshold.toFixed(2)} ` +
        `threshold, up from ${call.escalationHistory[0].toFixed(2)} at the start of the call.`,
    );
  }
  if (call.blocker) reasons.push(call.blocker);
  return reasons;
}

/** The pending handoff with everything the alert shows, or null. */
export function useHandoff() {
  const router = useRouter();
  const call = useCallCenter((s) => s.calls.find((c) => c.id === s.handoffCallId));
  const waitingTicks = useCallCenter((s) => s.tick - s.handoffStartedTick);
  const takeCall = useCallCenter((s) => s.takeCall);
  const dismiss = useCallCenter((s) => s.dismissHandoff);

  if (!call) return null;

  return {
    call,
    customer: CUSTOMERS[call.customerId],
    reasons: handoffReasons(call),
    waiting: formatDuration((waitingTicks * TICK_MS) / 1000),
    queue: call.topic.includes('loan') ? 'lending overflow' : 'card disputes',
    backupName: BACKUP_SPECIALIST,
    dismiss,
    sendToBackup: () => takeCall(call.id, BACKUP_SPECIALIST),
    take: () => {
      takeCall(call.id);
      router.push('/console');
    },
  };
}

export type Handoff = NonNullable<ReturnType<typeof useHandoff>>;
