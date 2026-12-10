import { describe, expect, it } from 'vitest';
import { REPLAY_SCRIPTS } from '@/data/replay-calls';
import { hasPressuringTone, isOnTheLine, say } from '@/lib/desk';
import { createReplayCall } from '@/lib/sources/replay';

const call = createReplayCall(REPLAY_SCRIPTS[0]);
const LINE = 'When will you pay it?';

describe('collector tone', () => {
  it('flags a pressuring take and not a respectful one of the same words', () => {
    expect(hasPressuringTone(say(call, LINE, 'respectful'))).toBe(false);
    expect(hasPressuringTone(say(call, LINE, 'pressuring'))).toBe(true);
  });

  it('leaves the latch and the allowed actions alone', () => {
    const flagged = say(call, LINE, 'pressuring');
    expect(flagged.latched).toBe(call.latched);
    expect(flagged.allowed).toBe(call.allowed);
  });

  it('does not count a call as live before it starts', () => {
    expect(isOnTheLine(call)).toBe(false);
  });
});
