import { describe, expect, it } from 'vitest';
import { distressNow } from '@/lib/distress';
import { createLiveCall, type LiveLine, parseMessage, receive, type ServerMessage } from '@/lib/sources/live';

const second = (brief?: { state: string; why: string }) => ({
  type: 'second',
  t: 1,
  speech: true,
  p: [0.4, 0.2, 0.4],
  arousal: 0,
  valence: 0,
  reading: { state: 'calm', confidence: 0.7, audio_ok: true },
  brief,
  action: 'continue',
  allowed: ['continue'],
  latched: false,
  reason: 'calm',
  ms: 1,
});

const hear = (message: object) =>
  [
    { type: 'start', engine: 'test', device: 'cpu', m: 0.5 } as ServerMessage,
    message as ServerMessage,
  ].reduce<LiveLine>(receive, { call: createLiveCall(1), running: false }).call;

describe('rule states and escalation', () => {
  it('shows a rule state without touching the latch', () => {
    const call = hear(second({ state: 'resigned', why: 'quieter than their normal' }));
    expect(call.state).toBe('resigned');
    expect(call.latched).toBe(false);
  });

  it('rejects a rule state it does not know', () => {
    expect(parseMessage(JSON.stringify(second({ state: 'bored', why: '' })))).toBeNull();
  });

  it('scales the distress probability as the backend does', () => {
    expect(distressNow(hear(second()))).toBeCloseTo(0.25);
    expect(distressNow(createLiveCall(1))).toBeNull();
  });
});
