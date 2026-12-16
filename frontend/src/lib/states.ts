import type { TagTone } from '@/components/ui/Tag/Tag';
import type { State } from '@/types/desk';

interface StateInfo {
  label: string;
  tone: TagTone;
  /** The state's colour, for lines, bars and dots. */
  colour: string;
  /** Its darker shade, readable as text. */
  ink: string;
  /** Predicted by the model, or derived by a rule on top of it. */
  source: 'model' | 'rule';
}

const state = (label: string, name: State, source: StateInfo['source']): StateInfo => ({
  label,
  tone: name,
  colour: `var(--color-${name})`,
  ink: `var(--color-${name}-ink)`,
  source,
});

export const STATES: Record<State, StateInfo> = {
  calm: state('Calm', 'calm', 'model'),
  stressed: state('Stressed', 'stressed', 'rule'),
  angry: state('Angry', 'angry', 'model'),
  distressed: state('Distressed', 'distressed', 'model'),
  resigned: state('Resigned', 'resigned', 'rule'),
};

/** Shown when the backend has told a person but not handed the call over. */
export const NOTICE = 'A person has been told: the borrower sounds upset. Ava carries on, with no pressure.';
