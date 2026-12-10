// Fake live-call engine. Swap this for real call events when there's a backend.
import { SETTINGS } from '@/config';
import { CALL_SCRIPTS } from '@/data/call-scripts';
import { EMOTIONS, escalationIndex } from '@/lib/emotions';
import { readings } from '@/lib/script';
import type { Call, CustomerId, Readings } from '@/types';

export const TICK_MS = 1400;
const HISTORY_LENGTH = 40;

export const clampReading = (value: number) => Math.max(0.02, Math.min(0.98, value));

/** Readings from the most recent spoken line that has any. */
function latestReadings(call: Pick<Call, 'script'>, shownLines: number, fallback: Readings): Readings {
  const spoken = call.script.slice(0, shownLines);
  return spoken.findLast((l) => l.readings)?.readings ?? fallback;
}

/** Moves one call forward by a tick: reveals lines, drifts emotions, flags handoffs. */
function advanceCall(call: Call, tick: number): Call {
  if (call.status === 'ended') return call;

  const aiHandled = call.status === 'ai' || call.status === 'pending';
  const speaks = aiHandled && tick % 2 === 0 && call.shownLines < call.script.length;
  const shownLines = speaks ? call.shownLines + 1 : call.shownLines;

  const target = latestReadings(call, shownLines, call.readings);
  const next = {} as Readings;
  for (const { id } of EMOTIONS) {
    const drift = (target[id] - call.readings[id]) * 0.35 + (Math.random() - 0.5) * 0.04;
    next[id] = clampReading(call.readings[id] + drift);
  }
  const escalation = escalationIndex(next);

  const askedForHuman = call.script.slice(0, shownLines).some((l) => l.asksForHuman);
  const needsPerson =
    call.status === 'ai' && !call.dismissed && (escalation >= SETTINGS.handoffThreshold || askedForHuman);

  return {
    ...call,
    shownLines,
    readings: next,
    escalation,
    escalationHistory: [...call.escalationHistory, escalation].slice(-HISTORY_LENGTH),
    status: needsPerson ? 'pending' : call.status,
    durationSeconds: call.durationSeconds + TICK_MS / 1000,
  };
}

/** Advances every call and picks the next handoff to alert on, if none is showing. */
export function advanceCalls(calls: Call[], tick: number, handoffCallId: string | null) {
  let nextHandoffId = handoffCallId;
  const nextCalls = calls.map((call) => {
    const next = advanceCall(call, tick);
    if (next.status !== 'pending' || next.alerted || nextHandoffId) return next;
    nextHandoffId = next.id;
    return { ...next, alerted: true };
  });
  return { calls: nextCalls, handoffCallId: nextHandoffId };
}

function createCall(
  id: string,
  customerId: CustomerId,
  topic: string,
  durationSeconds: number,
  shownLines: number,
  intent: string,
  overrides: Partial<Call> = {},
): Call {
  const script = [...CALL_SCRIPTS[customerId]];
  const start = latestReadings({ script }, shownLines, readings(0.1, 0.15, 0.2, 0.1, 0.6));
  const escalation = escalationIndex(start);

  return {
    id,
    customerId,
    topic,
    intent,
    durationSeconds,
    script,
    shownLines,
    status: 'ai',
    readings: { ...start },
    escalation,
    // A gentle ramp so the sparkline isn't flat when the page loads.
    escalationHistory: Array.from({ length: 30 }, (_, i) => escalation * (0.7 + (0.3 * i) / 29)),
    alerted: false,
    dismissed: false,
    usedSuggestions: [],
    completedActions: [],
    ...overrides,
  };
}

export function createInitialCalls(): Call[] {
  return [
    createCall('C-4821', 'okafor', 'Disputed card charge', 382, 7, 'Dispute status', {
      blocker: "Ava can't approve provisional credits over $1,000.",
    }),
    createCall('C-4824', 'brennan', 'Personal loan status', 515, 3, 'Loan application status'),
    createCall('C-4823', 'natarajan', 'Card lost abroad', 248, 4, 'Card replacement'),
    createCall('C-4826', 'ferreira', 'Online banking locked', 196, 4, 'Account access'),
    createCall('C-4827', 'matsuda', 'Overdraft fees', 171, 4, 'Fee refund'),
    createCall('C-4825', 'tanaka', 'Wire transfer limit', 133, 4, 'Limit change'),
    createCall('C-4822', 'reyes', 'Mortgage rate lock', 92, 4, 'Rate lock'),
    createCall('C-4828', 'whitfield', 'Estate account', 640, 6, 'Bereavement', {
      status: 'human',
      agent: 'Sam Kowalski',
    }),
  ];
}
