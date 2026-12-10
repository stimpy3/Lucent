import { describe, expect, it } from 'vitest';
import { REPLAY_SCRIPTS } from '@/data/replay-calls';
import { currentAction, guide, handBack, join, transcriptFor } from '@/lib/desk';
import { advanceReplay, createReplayCall, type ReplayCall } from '@/lib/sources/replay';
import { suggestionsFor } from '@/lib/suggestions';

function play(id: string, seconds = 200, from?: ReplayCall) {
  let call = from ?? createReplayCall(REPLAY_SCRIPTS.find((s) => s.id === id)!);
  for (let i = 0; i < seconds; i++) call = advanceReplay(call);
  return call;
}

describe('desk', () => {
  it('will not hand a latched call back to the bot', () => {
    const call = join(play('R-103'), 'Jordan Pike');
    expect(handBack(call)).toBe(call);
  });

  it('hands back a call that is not latched', () => {
    expect(handBack(join(play('R-101'), 'Jordan Pike')).status).toBe('ai');
  });

  it('never lets guidance change what is allowed', () => {
    const call = play('R-103');
    const guided = guide(call, 'push for payment today');
    expect(guided.allowed).toEqual(call.allowed);
    expect(guided.latched).toBe(true);
  });

  it.each(['R-103'])('%s offers no payment ask once latched', (id) => {
    const suggestions = suggestionsFor(play(id));
    expect(suggestions.length).toBeGreaterThan(0);
    expect(suggestions.some((s) => s.asksForPayment)).toBe(false);
  });

  it('marks a pressure line the latch stopped, and shows an allowed one as said', () => {
    const pressure = (id: string) =>
      transcriptFor(play(id)).find((i) => i.requests === 'push for payment today');
    expect(pressure('R-103')?.blocked).toBe(true);
    expect(pressure('R-101')?.blocked).toBe(false);
  });

  it('silences the bot while a person has the call', () => {
    const joined = join(play('R-101', 5), 'Jordan Pike');
    const after = play('R-101', 200, joined);
    expect(
      transcriptFor(after)
        .filter((i) => i.speaker === 'ai')
        .map((i) => i.at),
    ).toEqual([1]);
  });

  it('shows hand off as the action of a latched call', () => {
    expect(currentAction(play('R-103'))).toBe('hand off to a human');
  });

  it.each(['R-104', 'R-105', 'R-106'])('%s stops the pressure line without locking', (id) => {
    const call = play(id);
    expect(call.latched).toBe(false);
    expect(transcriptFor(call).find((i) => i.requests === 'push for payment today')?.blocked).toBe(true);
  });
});
