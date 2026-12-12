import { ESCALATION, HAND_OFF_ONLY } from '@/lib/guard';
import type { Action, DeskCall, SecondRecord, SpeechRecord } from '@/types/desk';

const withoutPressure = (call: DeskCall, allowed: readonly Action[]) =>
  call.noPressure ? allowed.filter((a) => !ESCALATION.includes(a)) : allowed;

/** What the borrower sounds like: the rule states where the backend gives them, else the model's. */
export const heardState = (record: SpeechRecord) => record.brief?.state ?? record.reading.state;

/** What actions go by: the model's reading. Stressed and resigned are shown, never acted on. */
export const actingState = (call: Pick<DeskCall, 'state'> & Partial<Pick<DeskCall, 'records'>>) =>
  call.records?.findLast((r) => r.speech)?.reading.state ?? call.state;

type NewCall = Pick<DeskCall, 'id' | 'borrowerId' | 'source' | 'title'> &
  Partial<Pick<DeskCall, 'noPressure' | 'lines'>>;

/** A call before anyone has spoken. */
export function emptyCall({ noPressure = false, lines = [], ...identity }: NewCall): DeskCall {
  return {
    ...identity,
    noPressure,
    lines,
    status: 'ai',
    records: [],
    turns: [],
    state: null,
    allowed: [],
    latched: false,
    latchedAt: null,
    reason: '',
    notes: [],
    agent: null,
    humanSpans: [],
  };
}

/** Adds one second to a call. A latch, once closed, never reopens, whatever later records say. */
export function applyRecord(call: DeskCall, record: SecondRecord): DeskCall {
  const latched = call.latched || record.latched;
  const justLatched = latched && !call.latched;
  const speech = record.speech ? record : null;

  return {
    ...call,
    records: [...call.records, record],
    turns: record.turn ? [...call.turns, record.turn] : call.turns,
    state: speech ? heardState(speech) : call.state,
    allowed: latched ? HAND_OFF_ONLY : withoutPressure(call, record.allowed ?? call.allowed),
    latched,
    latchedAt: justLatched ? record.t : call.latchedAt,
    reason: justLatched ? (record.reason ?? 'latched') : call.reason,
    status: latched && call.status === 'ai' ? 'pending' : call.status,
  };
}
