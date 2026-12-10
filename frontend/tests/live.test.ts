import { describe, expect, it } from 'vitest';
import { summarise } from '@/lib/latency';
import {
  createLiveCall,
  disconnect,
  type LiveLine,
  parseMessage,
  receive,
  type ServerMessage,
} from '@/lib/sources/live';

const start: ServerMessage = { type: 'start', engine: 'test', device: 'cpu', m: 1 };

const second = (t: number, latched = false): ServerMessage => ({
  type: 'second',
  t,
  speech: true,
  p: [0.9, 0.05, 0.05],
  arousal: null,
  valence: null,
  reading: { state: 'calm', confidence: 0.9, audio_ok: true },
  action: latched ? 'hand off to a human' : 'continue',
  allowed: latched ? ['hand off to a human'] : ['continue', 'push for payment today'],
  latched,
  reason: latched ? 'test latch' : 'calm',
  ms: 100,
});

const run = (...messages: ServerMessage[]) =>
  messages.reduce<LiveLine>(receive, { call: createLiveCall(1), running: false });

describe('live line', () => {
  it('hands off and drops pressure actions when the connection drops mid-call', () => {
    const line = disconnect(run(start, second(1)));
    expect(line.call.latched).toBe(true);
    expect(line.call.status).toBe('pending');
    expect(line.call.allowed).toEqual(['hand off to a human']);
  });

  it('leaves a finished call alone when the connection drops', () => {
    const line = run(start, second(1), { type: 'end', saved: 'x' });
    expect(disconnect(line)).toBe(line);
    expect(line.call.status).toBe('ended');
  });

  it('hands off on a backend error', () => {
    expect(run(start, { type: 'error', message: 'boom' }).call.latched).toBe(true);
  });

  it('keeps an old latch when a new run starts', () => {
    const first = run(start, second(1, true));
    const next = receive(first, start);
    expect(next.call.id).toBe('L-2');
    expect(next.call.latched).toBe(false);
    expect(first.call.latched).toBe(true);
  });

  it('never reopens a latch within a run', () => {
    expect(run(start, second(1, true), second(2)).call.allowed).toEqual(['hand off to a human']);
  });

  it.each(['not json', '{"type":"second","t":1}', '{"type":"mystery"}'])('rejects %s', (data) => {
    expect(parseMessage(data)).toBeNull();
  });
});

describe('summarise', () => {
  it('gives the last, median and 95th percentile', () => {
    const times = Array.from({ length: 20 }, (_, i) => (i + 1) * 10);
    expect(summarise(times)).toEqual({ last: 200, median: 100, p95: 190 });
    expect(summarise([])).toBeNull();
  });
});
