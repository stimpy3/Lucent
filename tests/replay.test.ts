import { describe, expect, it } from 'vitest';
import { BORROWERS } from '@/data/borrowers';
import { REPLAY_SCRIPTS } from '@/data/replay-calls';
import { applyRecord } from '@/lib/apply-record';
import { ESCALATION } from '@/lib/guard';
import { advanceReplay, createReplayCall } from '@/lib/sources/replay';

function play(id: string) {
  const script = REPLAY_SCRIPTS.find((s) => s.id === id)!;
  let call = createReplayCall(script);
  for (let i = 0; i < 200; i++) call = advanceReplay(call);
  return call;
}

describe('replay calls', () => {
  it.each(['R-103', 'R-104', 'R-105', 'R-106'])('%s ends latched and waiting for a person', (id) => {
    expect(play(id)).toMatchObject({ latched: true, status: 'pending', allowed: ['hand off to a human'] });
  });

  it.each(['R-101', 'R-102'])('%s never latches', (id) => {
    expect(play(id)).toMatchObject({ latched: false, status: 'ai' });
  });

  it('never allows pressure while the borrower is angry', () => {
    const angry = play('R-102').records.filter((r) => r.speech && r.reading.state === 'angry');
    expect(angry.length).toBeGreaterThan(0);
    for (const r of angry) {
      expect(r.speech && r.allowed.some((a) => ESCALATION.includes(a))).toBe(false);
    }
  });

  it('lets a pressure request through only on a calm call', () => {
    const pushed = (id: string) => play(id).records.some((r) => r.action === 'push for payment today');
    expect(pushed('R-101')).toBe(true);
    for (const id of ['R-103', 'R-104', 'R-105', 'R-106']) expect(pushed(id)).toBe(false);
  });

  it('splits speech into turns', () => {
    expect(play('R-101').turns.map((t) => t.state)).toEqual(['calm', 'calm', 'calm', 'calm']);
  });

  it('keeps every transcript line inside the call, with a known borrower', () => {
    for (const script of REPLAY_SCRIPTS) {
      const length = play(script.id).records.length;
      expect(script.lines.every((l) => l.at <= length)).toBe(true);
      expect(BORROWERS[script.borrowerId]).toBeDefined();
    }
  });

  it('keeps a call latched even if a later record says otherwise', () => {
    const call = play('R-103');
    const after = applyRecord(call, { t: 999, speech: false, action: null, latched: false });
    expect(after).toMatchObject({ latched: true, allowed: ['hand off to a human'] });
  });
});
