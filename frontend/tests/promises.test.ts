import { describe, expect, it } from 'vitest';
import { BORROWERS } from '@/data/borrowers';
import { REPLAY_SCRIPTS } from '@/data/replay-calls';
import { isVulnerable } from '@/lib/borrowers';
import { groupOf, statusAtCapture, TODAY } from '@/lib/promises';
import { advanceReplay, createReplayCall } from '@/lib/sources/replay';
import type { PaymentPromise } from '@/types/promise';

function play(id: string) {
  let call = createReplayCall(REPLAY_SCRIPTS.find((s) => s.id === id)!);
  for (let i = 0; i < 100; i++) call = advanceReplay(call);
  return call;
}

describe('promises', () => {
  it.each(['R-103', 'R-104', 'R-105', 'R-106'])('%s can only give a needs-human promise', (id) => {
    expect(statusAtCapture(play(id))).toBe('needs human');
  });

  it('takes a calm borrower at their word, without calling it certain', () => {
    expect(statusAtCapture(play('R-101'))).toBe('open');
  });

  it('needs a person when nobody has been heard', () => {
    expect(statusAtCapture({ latched: false, state: null })).toBe('needs human');
  });

  it('groups by status first, then by due date', () => {
    const group = (status: PaymentPromise['status'], due: string) =>
      groupOf({ status, due } as PaymentPromise);
    expect(group('needs human', '2026-12-01')).toBe('human');
    expect(group('open', '2026-12-01')).toBe('overdue');
    expect(group('open', TODAY)).toBe('today');
    expect(group('open', '2026-12-20')).toBe('upcoming');
    expect(group('kept', TODAY)).toBe('closed');
  });
});

describe('vulnerable borrower', () => {
  it('is marked once any call of theirs locks, and stays so after it is replayed', () => {
    const iyer = BORROWERS.iyer;
    expect(isVulnerable(iyer, [], [])).toBe(false);
    expect(isVulnerable(iyer, [play('R-103')], [])).toBe(true);
    expect(isVulnerable(iyer, [], ['iyer'])).toBe(true);
  });
});

describe('no pressure on a vulnerable borrower', () => {
  it('never allows it, however calm they sound', () => {
    let call = createReplayCall({ ...REPLAY_SCRIPTS[0], borrowerId: 'patil' });
    for (let i = 0; i < 100; i++) {
      call = advanceReplay(call);
      expect(call.allowed).not.toContain('push for payment today');
      expect(call.records.at(-1)).not.toHaveProperty('action', 'push for payment today');
    }
  });
});
