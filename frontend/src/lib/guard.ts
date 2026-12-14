// The safety latch for replay calls: a mirror of backend/lucent/latch.py, same rules and reason strings.
// Live calls trust the backend's own latch; this one makes scripted calls behave the same way.
// SYNC: change both files together. backend/tests/test_latch_sync.py feeds both the same readings and
// fails if they decide differently.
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
const BAD_AUDIO_LIMIT = 10; // poor-audio readings (about seconds) in a row that hand off; to be tested

// What closes the latch by itself. Resigned, sudden calm and no response are left out on purpose
// (decided 12 Dec): the first two only block pressure, and silence does nothing.
const LOCKING_STATES: readonly State[] = ['distressed'];
const LOCKING_FLAGS: readonly RedFlag[] = ['crying'];

export interface Guard {
  readonly latched: boolean;
  readonly reason: string;
  /** Whether each of the last few readings was bad. */
  readonly recent: readonly boolean[];
  readonly calmRun: number;
  readonly badAudioRun: number;
  /** Never offered pressure. */
  readonly vulnerable: boolean;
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
  badAudio?: boolean;
  /** Silence after a question: noted, nothing was heard to judge. */
  silent?: boolean;
}

export const newGuard = (vulnerable = false): Guard => ({
  latched: false,
  reason: '',
  recent: [],
  calmRun: 0,
  badAudioRun: 0,
  vulnerable,
});

const unusable = (unsure: string, redFlag: RedFlag | null = null, confidence = 0): CleanReading => ({
  state: null,
  confidence,
  redFlag,
  unsure,
});

/** Turns anything into a reading. Never throws. */
function clean(input: unknown): CleanReading {
  try {
    if (typeof input !== 'object' || input === null || Array.isArray(input)) {
      return unusable('missing or broken reading');
    }
    const raw = input as Record<string, unknown>;
    const redFlag = RED_FLAGS.find((f) => f === raw.red_flag) ?? null;
    const state = STATES.find((s) => s === raw.state);
    const confidence = raw.confidence;
    if (raw.audio_ok === false) return { ...unusable('poor audio', redFlag), badAudio: true };
    if ((raw.state ?? null) === null && redFlag === 'no_response') {
      return { ...unusable('no response', redFlag), silent: true };
    }
    if (!state) return unusable('unknown state', redFlag);
    if (typeof confidence !== 'number' || !(confidence >= 0 && confidence <= 1)) {
      return unusable('nonsense confidence', redFlag);
    }
    if (raw.audio_ok !== undefined && raw.audio_ok !== true) {
      return unusable('unreadable audio flag', redFlag, confidence);
    }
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

  const { state, confidence, redFlag, unsure, badAudio, silent } = clean(reading);
  // Poor audio and silence are skipped: they are not bad readings. Silence changes nothing at all.
  const skipped = badAudio || silent;
  const calm = state === 'calm' && confidence >= ESCALATE_CONFIDENCE && !redFlag;
  const next: Guard = {
    ...guard,
    badAudioRun: silent ? guard.badAudioRun : badAudio ? guard.badAudioRun + 1 : 0,
    recent: skipped
      ? guard.recent
      : [...guard.recent, state === null || LOCKING_STATES.includes(state)].slice(-ALERT_WINDOWS),
    calmRun: silent ? guard.calmRun : calm ? guard.calmRun + 1 : 0,
  };

  if (redFlag && LOCKING_FLAGS.includes(redFlag)) return handOff(next, `red flag: ${redFlag}`);
  if (next.recent.filter(Boolean).length >= ALERT_NEEDED) {
    return handOff(next, 'distress or unsure in 2 of the last 3 windows');
  }
  if (next.badAudioRun >= BAD_AUDIO_LIMIT) {
    return handOff(next, `poor audio for ${BAD_AUDIO_LIMIT} windows`);
  }

  const pressureOpen = next.calmRun >= CALM_RUN_FOR_ESCALATION && !next.vulnerable;
  const allowed = pressureOpen ? [...SAFE_ACTIONS, ...ESCALATION] : SAFE_ACTIONS;
  // After silence, carry on as before it: 'continue' only if the last thing heard was calm.
  const settled = silent ? next.calmRun > 0 : state === 'calm';
  let action: Action = settled ? 'continue' : 'slow down and empathise';
  let reason = silent ? 'silence' : state === 'calm' ? 'calm' : `${state ?? unsure}: slow down`;
  if (redFlag) reason += `; ${redFlag} noted, not locked`;

  // Anything that is not one of the six actions is ignored, as the backend ignores it.
  const wanted = ALL_ACTIONS.find((a) => a === requested);
  if (wanted && allowed.includes(wanted)) {
    if (wanted === 'hand off to a human') return handOff(next, 'handed off on request');
    action = wanted;
    reason = 'requested and allowed';
  } else {
    if (next.vulnerable) reason += '; vulnerable borrower: no pressure';
    if (wanted) reason += `; '${wanted}' blocked`;
  }

  return { guard: next, decision: { action, latched: false, reason, allowed } satisfies Decision };
}

/** Every action, in the order the console lists them. */
export const ALL_ACTIONS: readonly Action[] = [...SAFE_ACTIONS, ...ESCALATION];
