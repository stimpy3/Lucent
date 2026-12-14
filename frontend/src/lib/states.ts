import type { TagTone } from '@/components/ui/Tag/Tag';
import type { State } from '@/types/desk';

interface StateInfo {
  label: string;
  tone: TagTone;
  /** Predicted by the model, or derived by a rule on top of it. */
  source: 'model' | 'rule';
  /** A state from the problem statement that is merged into this one. */
  covers?: 'cooperative' | 'evasive';
}

export const STATES: Record<State, StateInfo> = {
  calm: { label: 'Calm', tone: 'neutral', source: 'model', covers: 'cooperative' },
  stressed: { label: 'Stressed', tone: 'accent', source: 'rule', covers: 'evasive' },
  angry: { label: 'Angry', tone: 'outline', source: 'model' },
  distressed: { label: 'Distressed', tone: 'alert', source: 'model' },
  resigned: { label: 'Possibly resigned', tone: 'ink', source: 'rule' },
};

/** Why "possibly": the rule hears loudness and energy, not whether they agreed, and is untuned. */
export const RESIGNED_REASON =
  'Quieter and lower in energy than at the start of the call. A guess from the voice alone: it cannot tell whether they agree, and it changes nothing.';
