// Mirrors backend/tests/test_latch.py, so the two latches stay in step.
import { describe, expect, it } from 'vitest';
import { ESCALATION, type Guard, newGuard, stepGuard } from '@/lib/guard';
import type { Action } from '@/types/desk';

const PUSH: Action = 'push for payment today';
const HAND_OFF: Action = 'hand off to a human';
const calm = { state: 'calm', confidence: 0.9 };
const angry = { state: 'angry', confidence: 0.9 };
const distressed = { state: 'distressed', confidence: 0.9 };

function run(readings: unknown[], requested: Action = PUSH) {
  let guard: Guard = newGuard();
  const decisions = readings.map((reading) => {
    const result = stepGuard(guard, reading, requested);
    guard = result.guard;
    return result.decision;
  });
  return { guard, decisions };
}

describe('latch', () => {
  it('allows pressure only after three calm readings', () => {
    const { decisions } = run([calm, calm, calm, calm]);
    expect(decisions.map((d) => d.action)).toEqual(['continue', 'continue', PUSH, PUSH]);
  });

  it('latches on two distressed readings out of three', () => {
    const { decisions } = run([calm, distressed, calm, distressed]);
    expect(decisions[1].latched).toBe(false);
    expect(decisions[3]).toMatchObject({ latched: true, action: HAND_OFF, allowed: [HAND_OFF] });
  });

  it('blocks pressure on resigned without latching', () => {
    const resigned = { state: 'resigned', confidence: 0.8 };
    const { guard, decisions } = run([calm, calm, calm, resigned, resigned, resigned]);
    expect(guard.latched).toBe(false);
    expect(decisions.slice(3).every((d) => !d.allowed.includes(PUSH))).toBe(true);
  });

  it('lets silence after a question change nothing', () => {
    const silence = { state: null, red_flag: 'no_response' };
    const { decisions } = run([calm, calm, calm, silence, silence]);
    expect(decisions.slice(3).every((d) => d.allowed.includes(PUSH))).toBe(true);
  });

  it('notes sudden calm without latching', () => {
    for (const red_flag of ['sudden_calm']) {
      const { guard, decisions } = run([calm, calm, calm, { ...calm, red_flag }]);
      expect(guard.latched).toBe(false);
      expect(decisions[3].reason).toContain(`${red_flag} noted`);
      expect(decisions[3].allowed).not.toContain(PUSH);
    }
  });

  it('skips a short patch of poor audio and latches on a long one', () => {
    const noisy = { state: null, audio_ok: false };
    const short = run([calm, calm, calm, ...Array(9).fill(noisy)]);
    expect(short.guard.latched).toBe(false);
    expect(short.decisions.slice(3).every((d) => !d.allowed.includes(PUSH))).toBe(true);
    expect(run(Array(10).fill(noisy)).guard.latched).toBe(true);
  });

  it('latches at once on a red flag', () => {
    const { decisions } = run([calm, { ...calm, red_flag: 'crying' }]);
    expect(decisions[1].latched).toBe(true);
    expect(decisions[1].reason).toContain('crying');
  });

  it('stays latched however calm the caller becomes', () => {
    const { decisions } = run([distressed, distressed, ...Array(50).fill(calm)]);
    expect(decisions.slice(1).every((d) => d.action === HAND_OFF)).toBe(true);
  });

  it('blocks pressure on anger without latching', () => {
    const { guard, decisions } = run([calm, calm, calm, angry]);
    expect(guard.latched).toBe(false);
    expect(decisions[3].action).toBe('slow down and empathise');
    expect(decisions[3].allowed.some((a) => ESCALATION.includes(a))).toBe(false);
  });

  it('needs three fresh calm readings after anger', () => {
    const { decisions } = run([calm, calm, calm, angry, calm, calm, calm]);
    expect(decisions.slice(4).map((d) => d.action)).toEqual(['continue', 'continue', PUSH]);
  });

  it('counts missing, junk, low-confidence and poor-audio readings as bad', () => {
    const bad = [
      null,
      'junk',
      { state: 'happy', confidence: 0.9 },
      { state: 'calm', confidence: 5 },
      { state: 'calm', confidence: Number.NaN },
      { state: 'calm', confidence: 0.4 },
    ];
    for (const reading of bad) expect(run([reading, reading]).guard.latched).toBe(true);
  });

  it('never allows pressure on calm readings under 0.7 confidence', () => {
    const { decisions } = run(Array(5).fill({ state: 'calm', confidence: 0.6 }));
    expect(decisions.every((d) => d.action === 'continue')).toBe(true);
  });

  it('latches when a handoff is requested', () => {
    const { guard, decisions } = run([calm], HAND_OFF);
    expect(guard.latched).toBe(true);
    expect(decisions[0].reason).toBe('handed off on request');
  });

  it('fails safe if reading the input throws', () => {
    const broken = {
      get state(): string {
        throw new Error('boom');
      },
    };
    expect(run([broken, broken]).guard.latched).toBe(true);
  });
});
