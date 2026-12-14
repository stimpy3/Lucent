import type { TagTone } from '@/components/ui/Tag/Tag';
import type { State } from '@/types/desk';

interface StateInfo {
  label: string;
  tone: TagTone;
  /** Predicted by the model, or derived by a rule on top of it. */
  source: 'model' | 'rule';
}

export const STATES: Record<State, StateInfo> = {
  calm: { label: 'Calm', tone: 'neutral', source: 'model' },
  stressed: { label: 'Stressed', tone: 'accent', source: 'rule' },
  angry: { label: 'Angry', tone: 'outline', source: 'model' },
  distressed: { label: 'Distressed', tone: 'alert', source: 'model' },
  resigned: { label: 'Resigned', tone: 'ink', source: 'rule' },
};
