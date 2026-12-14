import { describe, expect, it } from 'vitest';
import { REPLAY_SCRIPTS } from '@/data/replay-calls';
import { blockedActions, opener, timeline } from '@/lib/handoff-brief';
import { advanceReplay, createReplayCall } from '@/lib/sources/replay';

function play(id: string, seconds = 200) {
  let call = createReplayCall(REPLAY_SCRIPTS.find((s) => s.id === id)!);
  for (let i = 0; i < seconds; i++) call = advanceReplay(call);
  return call;
}

describe('hand-off brief', () => {
  it('shows the states as stretches that do not overlap', () => {
    const stretches = timeline(play('R-103'));
    expect(stretches.length).toBeGreaterThan(1);
    stretches.slice(1).forEach((s, i) => {
      expect(s.from).toBeGreaterThan(stretches[i].to);
      expect(s.state).not.toBe(stretches[i].state);
    });
  });

  it('lists what is blocked on a locked call and nothing on an open one', () => {
    const locked = blockedActions(play('R-103'));
    expect(locked.never).toContain('push for payment today');
    expect(locked.tried.length).toBeGreaterThan(0);
    expect(blockedActions(play('R-101'))).toEqual({ never: [], tried: [] });
  });

  it('never opens by asking for money', () => {
    for (const reason of ['red flag: crying', 'poor audio for 10 windows', 'handed off on request', 'distress']) {
      for (const noPressure of [true, false]) {
        expect(opener({ reason, noPressure })).not.toMatch(/pay(ment)? (today|now\?)|instalment|overdue/i);
      }
    }
  });
});
