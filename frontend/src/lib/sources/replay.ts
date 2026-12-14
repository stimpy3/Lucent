// Plays a scripted call one second at a time, through the same latch rules the backend uses.
import { BORROWERS } from '@/data/borrowers';
import type { ReplayScript, Segment } from '@/data/replay-calls';
import { applyRecord, emptyCall } from '@/lib/apply-record';
import { type Guard, ESCALATION, newGuard, stepGuard } from '@/lib/guard';
import type { DeskCall, SecondRecord, State, Turn } from '@/types/desk';

export interface ReplayCall extends DeskCall {
  script: ReplayScript;
  guard: Guard;
}

/** `noPressure` is on for a borrower recorded as vulnerable, or whose earlier call locked. */
export function createReplayCall(
  script: ReplayScript,
  noPressure = BORROWERS[script.borrowerId]?.vulnerable ?? false,
): ReplayCall {
  const { id, borrowerId, title, lines } = script;
  const call = emptyCall({ id, borrowerId, source: 'replay', title, noPressure, lines });
  return { ...call, script, guard: newGuard() };
}

const duration = (script: ReplayScript) => script.segments.reduce((sum, s) => sum + s.seconds, 0);

/** The segment covering second `t` (1-based), and whether it is that segment's first second. */
function segmentAt(script: ReplayScript, t: number) {
  let start = 0;
  for (const segment of script.segments) {
    if (t <= start + segment.seconds) return { segment };
    start += segment.seconds;
  }
  return null;
}

/** P(calm, angry, distressed) as the model would put it for a scripted state. */
function probabilities({ state, confidence }: Segment): [number, number, number] {
  const rest = (1 - confidence) / 2;
  const index = state === 'angry' ? 1 : state === 'distressed' ? 2 : 0;
  const p: [number, number, number] = [rest, rest, rest];
  p[index] = confidence;
  return p;
}

/** The turn that ends at second `end`, if speech was running up to it. */
function closingTurn(records: SecondRecord[], end: number): Turn | undefined {
  const spoken = [];
  for (let i = records.length - 1; i >= 0; i--) {
    const record = records[i];
    if (!record.speech || record.turn) break;
    spoken.unshift(record);
  }
  if (spoken.length === 0) return undefined;

  const counts = new Map<State, number>();
  for (const r of spoken) counts.set(r.reading.state, (counts.get(r.reading.state) ?? 0) + 1);
  const [state, count] = [...counts].sort((a, b) => b[1] - a[1])[0];
  return { start: spoken[0].t - 1, end, state, confidence: count / spoken.length };
}

export const isFinished = (call: ReplayCall) => call.records.length >= duration(call.script);

/** Moves a replay call on by one second. Returns it unchanged once the script is over. */
export function advanceReplay(call: ReplayCall): ReplayCall {
  const t = call.records.length + 1;
  const found = segmentAt(call.script, t);
  if (!found || call.status === 'ended') return call;
  const { segment } = found;

  let guard = call.guard;
  let record: SecondRecord;

  if (segment.state === null) {
    const turn = closingTurn(call.records, t - 1);
    record = { t, speech: false, action: null, latched: guard.latched, turn };
  } else {
    // As in the backend: stressed and resigned are shown, while the latch hears the model (calm).
    const rule = segment.state === 'stressed' || segment.state === 'resigned';
    const reading = {
      state: rule ? ('calm' as const) : segment.state,
      confidence: segment.confidence,
      audio_ok: true,
      red_flag: segment.redFlag,
    };
    const wanted = call.script.lines.find((l) => l.at === t)?.requests;
    const requested = call.noPressure && wanted && ESCALATION.includes(wanted) ? undefined : wanted;
    const result = stepGuard(guard, reading, requested);
    guard = result.guard;
    record = {
      t,
      speech: true,
      p: probabilities(segment),
      arousal: segment.arousal,
      valence: segment.valence,
      reading,
      brief: rule ? { state: segment.state, why: '' } : undefined,
      action: result.decision.action,
      allowed: [...result.decision.allowed],
      latched: result.decision.latched,
      reason: result.decision.reason,
      ms: null,
    };
  }

  const next: ReplayCall = { ...call, ...applyRecord(call, record), guard };
  // The script is over: close the last turn too.
  if (t === duration(call.script) && record.speech) {
    const turn = closingTurn(next.records, t);
    if (turn) next.turns = [...next.turns, turn];
  }
  return next;
}
