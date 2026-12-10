// The shape of a call, matching what the backend sends (backend/lucent/pipeline.py).
// State and action strings are exactly the backend's, so nothing is translated between them.

export type ModelState = 'calm' | 'angry' | 'distressed';
export type State = ModelState | 'stressed' | 'resigned';
export type RedFlag = 'crying' | 'sudden_calm' | 'no_response';

export type Action =
  | 'continue'
  | 'slow down and empathise'
  | 'offer restructuring'
  | 'hand off to a human'
  | 'push for payment today'
  | 'warn about consequences';

export interface Reading {
  state: State;
  confidence: number;
  audio_ok: boolean;
  red_flag?: RedFlag;
}

export interface Turn {
  start: number;
  end: number;
  state: State;
  confidence: number;
}

export interface SilentRecord {
  /** Set once the call is locked. */
  reason?: string;
  /** A flag that silence itself raised. */
  red_flag?: RedFlag;
  /** Why speech was not read: 'poor audio', or a sound that is not speech. */
  skipped?: string;
  /** Set when the latch had something to say about a second with no reading (it never opens pressure). */
  allowed?: Action[];
  t: number;
  speech: false;
  action: null;
  latched: boolean;
  turn?: Turn;
}

export interface SpeechRecord {
  t: number;
  speech: true;
  /** P(calm, angry, distressed), before the backend's distressed scaling. */
  p: [number, number, number];
  /** -1 to 1. Null with the emotion2vec+ engine. */
  arousal: number | null;
  valence: number | null;
  reading: Reading;
  /** The state with the stressed and resigned rules applied. Shown only: the latch uses `reading`. */
  brief?: { state: State; why: string };
  action: Action;
  allowed: Action[];
  latched: boolean;
  reason: string;
  /** Processing time. Null on replay calls, which are not measured. */
  ms: number | null;
  turn?: Turn;
}

export type SecondRecord = SilentRecord | SpeechRecord;

export type DeskStatus = 'ai' | 'pending' | 'human' | 'ended';

export type CollectorTone = 'respectful' | 'pressuring';

export interface TranscriptEntry {
  /** Second of the call at which it is said. */
  at: number;
  speaker: 'ai' | 'cust' | 'agent' | 'sys';
  text: string;
  /** English, for lines in another language. */
  translation?: string;
  /** What the bot script wants to do with this line. The latch decides whether it may. */
  requests?: Action;
  /** How a collector said it. Scripted: no model detects this. */
  tone?: CollectorTone;
}

/** A call as the desk shows it, whether its records come from the backend or from a script. */
export interface DeskCall {
  id: string;
  /** Null for the live line, where the caller is not known. */
  borrowerId: string | null;
  source: 'replay' | 'live';
  title: string;
  status: DeskStatus;
  records: SecondRecord[];
  turns: Turn[];
  /** The backend's distress scaling (m) for this call. Absent on scripted calls. */
  scale?: number;
  /** Latest state heard; null until someone speaks. */
  state: State | null;
  allowed: readonly Action[];
  /** The borrower is vulnerable: pressure is never allowed on this call. */
  noPressure: boolean;
  latched: boolean;
  /** Second at which the latch closed, and why. */
  latchedAt: number | null;
  reason: string;
  /** Scripted lines; empty on the live line, which has no transcript. */
  lines: TranscriptEntry[];
  /** Added while the call runs: joins, guidance, what the specialist said. */
  notes: TranscriptEntry[];
  /** The specialist who last joined. */
  agent: string | null;
  /** Stretches when a person had the call, so the bot was silent. `to` is null while they still do. */
  humanSpans: { from: number; to: number | null }[];
}
