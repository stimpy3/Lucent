// What the backend's /dev endpoints send: one record per second, with every stage's values.
import type { Scores } from '@/components/ui/ScoreBars/ScoreBars';
import type { State } from '@/types/desk';

export interface DevEngine {
  engine: string;
  encoder: string;
  device: string;
  m: number;
  /** The engine runs our own GRU, so its layers can be shown. */
  gru: boolean;
  tagger: boolean;
  /** Name of the speech recogniser, or null when Ava cannot hear words. */
  recognizer: string | null;
}

export interface CallInfo extends DevEngine {
  id: string;
  greeting: string;
  /** Their audio (base64 WAV), from the Sarvam Ava only. */
  audio?: string | null;
  handoff_audio?: string | null;
  /** Sent at the start, so it can be said even if the backend is gone. */
  handoff: string;
  borrower: string;
  overdue: number;
  /** How fast the greeting is spoken; 1 = normal. */
  speed: number;
}

/** How the agent should sound. */
export interface Tone {
  id: string;
  tone: string;
  speed: number;
}

export interface DevTrace {
  window_s: number;
  frames_db: number[];
  threshold_db: number;
  voiced: boolean[];
  voiced_s: number;
  pause: boolean;
  level_db: number;
  peak: number;
  /** dB in 16 bands of 500 Hz: the new second as recorded, and as the model hears it. */
  spectrum_in?: number[];
  spectrum_model?: number[];
  /** (steps, layers, bins): neighbouring features averaged. */
  features?: number[][][];
  feature_dim?: number;
  layer_weights?: number[];
  projection?: number[][];
  /** (GRU layers, units) after this second. */
  memory?: number[][];
  logits?: number[];
  /** The nine labels of emotion2vec+ as downloaded. */
  labels?: Record<string, number>;
  ms?: { encoder?: number; network?: number };
  p_scaled?: number[];
  m?: number;
  turn_so_far: State[];
  latch: {
    recent_bad: boolean[];
    calm_run: number;
    distress_heard: boolean;
    notice: boolean;
    latched: boolean;
    reason: string;
  };
}

export interface DevRecord {
  t: number;
  speech: boolean;
  skipped?: string;
  /** Why this second's audio could not be trusted. */
  audio_problem?: string;
  /** One of the first spoken seconds: read, but nothing acts on it. */
  warming?: boolean;
  /** A sigh or heavy breathing heard lately, and whether it made this second read distressed. */
  sound_near?: string;
  sound_helped?: string;
  red_flag?: string;
  /** On the second a talk-over is counted: how many so far. */
  talk_over?: number;
  /** Talked over often enough that pressure is closed. */
  easing?: boolean;
  p?: number[];
  /** All five states as the decision sees them; stressed and resigned are rule strengths. */
  scores?: Scores;
  tags?: (Record<string, number> & { heard?: string[] }) | null;
  arousal?: number | null;
  valence?: number | null;
  reading?: {
    state: State;
    confidence: number;
    audio_ok: boolean;
    audio_problem?: string;
    red_flag?: string;
  };
  brief?: { state: State; why: string; baseline_s: number | null };
  ladder?: { level: number; proposed: string | null; why: string };
  action: string | null;
  allowed?: string[];
  /** How the agent should sound now. Null once the call is locked. */
  tone: Tone | null;
  latched: boolean;
  /** A person has been told; the call goes on (the backend's LUCENT_NOTICE=1 only). */
  notice?: boolean;
  reason?: string;
  ms?: number;
  turn?: { start: number; end: number; state: State; confidence: number };
  trace: DevTrace;
}
