// The safety latch for replay calls: a mirror of backend/lucent/latch.py, same rules and reason strings.
// Live calls trust the backend's own latch; this one makes scripted calls behave the same way.
import type { Action, RedFlag, State } from '@/types/desk';

export const ESCALATION: readonly Action[] = ['push for payment today', 'warn about consequences'];
const SAFE_ACTIONS: readonly Action[] = [
  'continue',
  'slow down and empathise',
  'offer restructuring',
  'hand off to a human',
];
/** All that is left once the latch closes. */
export const HAND_OFF_ONLY: readonly Action[] = ['hand off to a human'];

const STATES: readonly State[] = ['calm', 'stressed', 'angry', 'distressed', 'resigned'];
const RED_FLAGS: readonly RedFlag[] = ['crying', 'sudden_calm', 'no_response'];

const MIN_CONFIDENCE = 0.5; // below this a reading is "unsure"
const ESCALATE_CONFIDENCE = 0.7; // calm readings need this much to count towards pressure
const ALERT_WINDOWS = 3; // look at the last 3 readings ...
const ALERT_NEEDED = 2; // ... and 2 bad ones close the latch
const CALM_RUN_FOR_ESCALATION = 3;

export interface Guard {
  readonly latched: boolean;
  readonly reason: string;
  /** Whether each of the last few readings was bad. */
  readonly recent: readonly boolean[];
  readonly calmRun: number;
}

export interface Decision {
  action: Action;
  latched: boolean;
  reason: string;
  /** Actions the UI may offer; the rest are greyed out. */
  allowed: readonly Action[];
}

interface CleanReading {
  state: State | null;
  confidence: number;
  redFlag: RedFlag | null;
  unsure: string | null;
}

export const newGuard = (): Guard => ({ latched: false, reason: '', recent: [], calmRun: 0 });

const unusable = (unsure: string, redFlag: RedFlag | null = null, confidence = 0): CleanReading => ({
  state: null,
  confidence,
  redFlag,
  unsure,
});

/** Turns anything into a reading. Never throws. */
function clean(input: unknown): CleanReading {
  try {
    if (typeof input !== 'object' || input === null) return unusable('missing or broken reading');
    const raw = input as Record<string, unknown>;
    const redFlag = RED_FLAGS.find((f) => f === raw.red_flag) ?? null;
    const state = STATES.find((s) => s === raw.state);
    const confidence = raw.confidence;
    if (!state) return unusable('unknown state', redFlag);
    if (typeof confidence !== 'number' || !(confidence >= 0 && confidence <= 1)) {
      return unusable('nonsense confidence', redFlag);
    }
    if ((raw.audio_ok ?? true) !== true) return unusable('poor audio', redFlag, confidence);
    if (confidence < MIN_CONFIDENCE) return unusable('low confidence', redFlag, confidence);
    return { state, confidence, redFlag, unsure: null };
  } catch {
    return unusable('reading could not be read');
  }
}

function handOff(guard: Guard, reason: string) {
  const closed: Guard = { ...guard, latched: true, reason: guard.latched ? guard.reason : reason };
  const decision: Decision = {
    action: 'hand off to a human',
    latched: true,
    reason: closed.reason,
    allowed: HAND_OFF_ONLY,
  };
  return { guard: closed, decision };
}

/** Feeds one reading in. `requested` is what the bot wants to do; it happens only if it is safe. */
export function stepGuard(guard: Guard, reading: unknown, requested?: Action) {
  if (guard.latched) return handOff(guard, guard.reason);

  const { state, confidence, redFlag, unsure } = clean(reading);
  const bad = state === null || state === 'distressed' || state === 'resigned';
  const next: Guard = {
    ...guard,
    recent: [...guard.recent, bad].slice(-ALERT_WINDOWS),
    calmRun: state === 'calm' && confidence >= ESCALATE_CONFIDENCE ? guard.calmRun + 1 : 0,
  };

  if (redFlag) return handOff(next, `red flag: ${redFlag}`);
  if (next.recent.filter(Boolean).length >= ALERT_NEEDED) {
    return handOff(next, 'distress, resigned or unsure in 2 of the last 3 windows');
  }

  const allowed = next.calmRun >= CALM_RUN_FOR_ESCALATION ? [...SAFE_ACTIONS, ...ESCALATION] : SAFE_ACTIONS;
  let action: Action = state === 'calm' ? 'continue' : 'slow down and empathise';
  let reason = state === 'calm' ? 'calm' : `${state ?? unsure}: slow down`;

  if (requested && allowed.includes(requested)) {
    if (requested === 'hand off to a human') return handOff(next, 'handed off on request');
    action = requested;
    reason = 'requested and allowed';
  } else if (requested) {
    reason += `; '${requested}' blocked`;
  }

  return { guard: next, decision: { action, latched: false, reason, allowed } satisfies Decision };
}

/** Every action, in the order the console lists them. */
export const ALL_ACTIONS: readonly Action[] = [...SAFE_ACTIONS, ...ESCALATION];
