// What the backend's /dev endpoints send: one record per second, with every stage's values.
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
  /** Name of the hosted voice service wording and speaking Ava's replies, or null for the fixed lines. */
  voice?: string | null;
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
  latch: { recent_bad: boolean[]; calm_run: number; latched: boolean; reason: string };
}

export interface DevRecord {
  t: number;
  speech: boolean;
  /** One of the call's first spoken seconds: read, but it acts on nothing. */
  warming?: boolean;
  /** A sigh or breathing heard in the last few spoken seconds. */
  sound_near?: string;
  /** Set when that sound made this second read as distressed. */
  sound_helped?: string;
  skipped?: string;
  red_flag?: string;
  p?: number[];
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
  latched: boolean;
  reason?: string;
  ms?: number;
  turn?: { start: number; end: number; state: State; confidence: number };
  trace: DevTrace;
}
