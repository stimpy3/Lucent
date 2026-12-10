// Turns the backend's messages into live calls. Anything that goes wrong closes the latch.
import { applyRecord } from '@/lib/apply-record';
import type { DeskCall, SecondRecord, Turn } from '@/types/desk';

export const LIVE_API = '/api/lucent';

export interface Engine {
  engine: string;
  device: string;
  m: number;
}

export type ServerMessage =
  | ({ type: 'start' } & Engine)
  | ({ type: 'second' } & SecondRecord)
  | { type: 'turn'; turn: Turn }
  | { type: 'end'; saved: string }
  | { type: 'error'; message: string };

export function createLiveCall(number: number): DeskCall {
  return {
    id: `L-${number}`,
    borrowerId: null,
    source: 'live',
    title: 'Not started',
    status: 'ai',
    records: [],
    turns: [],
    state: null,
    allowed: [],
    noPressure: false,
    latched: false,
    latchedAt: null,
    reason: '',
    lines: [],
    notes: [],
    agent: null,
    humanSpans: [],
  };
}

/** Reads one event. Null if it is not a message we can trust. */
export function parseMessage(data: string): ServerMessage | null {
  try {
    const message = JSON.parse(data);
    if (message.type === 'second') {
      const { t, speech, latched, reading, allowed, p } = message;
      if (!Number.isFinite(t) || typeof speech !== 'boolean' || typeof latched !== 'boolean') return null;
      if (speech && !(reading?.state && Array.isArray(allowed) && p?.length === 3)) return null;
    }
    return ['start', 'second', 'turn', 'end', 'error'].includes(message.type) ? message : null;
  } catch {
    return null;
  }
}

/** Closes the latch on a call we can no longer hear. */
export function failSafe(call: DeskCall, reason: string): DeskCall {
  if (call.latched) return call;
  return {
    ...call,
    latched: true,
    latchedAt: call.records.at(-1)?.t ?? 0,
    reason,
    allowed: ['hand off to a human'],
    status: call.status === 'ai' ? 'pending' : call.status,
  };
}

export interface LiveLine {
  call: DeskCall;
  /** A run is in progress on the backend. */
  running: boolean;
}

/** The live line after one message. `start` begins a new call; an old latch stays on the old one. */
export function receive(line: LiveLine, message: ServerMessage): LiveLine {
  const { call } = line;
  switch (message.type) {
    case 'start': {
      const used = call.records.length > 0 || call.latched;
      const next = used ? createLiveCall(Number(call.id.slice(2)) + 1) : call;
      return { call: { ...next, title: 'Live call' }, running: true };
    }
    case 'second': {
      const record: SecondRecord & { type?: string } = { ...message };
      delete record.type;
      return { call: { ...applyRecord(call, record), title: 'Live call' }, running: true };
    }
    case 'turn':
      return { ...line, call: { ...call, turns: [...call.turns, message.turn] } };
    case 'end':
      return {
        call: { ...call, title: 'Call finished', status: call.status === 'ai' ? 'ended' : call.status },
        running: false,
      };
    case 'error':
      return { ...line, call: failSafe(call, `backend error: ${message.message}`) };
  }
}

/** The connection dropped. */
export function disconnect(line: LiveLine): LiveLine {
  return line.running
    ? { call: failSafe(line.call, 'connection to the backend lost'), running: false }
    : line;
}
