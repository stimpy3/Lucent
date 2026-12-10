import { ESCALATION } from '@/lib/guard';
import type { Action, DeskCall, SecondRecord } from '@/types/desk';

const HAND_OFF_ONLY: readonly Action[] = ['hand off to a human'];

const withoutPressure = (call: DeskCall, allowed: readonly Action[]) =>
  call.noPressure ? allowed.filter((a) => !ESCALATION.includes(a)) : allowed;

/** Adds one second to a call. A latch, once closed, never reopens, whatever later records say. */
export function applyRecord(call: DeskCall, record: SecondRecord): DeskCall {
  const latched = call.latched || record.latched;
  const justLatched = latched && !call.latched;
  const speech = record.speech ? record : null;

  return {
    ...call,
    records: [...call.records, record],
    turns: record.turn ? [...call.turns, record.turn] : call.turns,
    state: speech?.reading.state ?? call.state,
    allowed: latched ? HAND_OFF_ONLY : withoutPressure(call, speech?.allowed ?? call.allowed),
    latched,
    latchedAt: justLatched ? record.t : call.latchedAt,
    reason: justLatched ? (speech?.reason ?? 'latched') : call.reason,
    status: latched && call.status === 'ai' ? 'pending' : call.status,
  };
}
