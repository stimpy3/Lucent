import { Tag } from '@/components/ui/Tag/Tag';
import { STATES } from '@/lib/states';
import type { State } from '@/types/desk';

interface StateTagProps {
  state: State;
  /** 0 to 1; shown as a percentage. */
  confidence?: number;
}

/** The one way a borrower state is shown. Rule-derived states say so. */
export function StateTag({ state, confidence }: StateTagProps) {
  const { label, tone, source } = STATES[state];

  return (
    <Tag tone={tone} dot>
      {label}
      {confidence !== undefined && ` ${Math.round(confidence * 100)}%`}
      {source === 'rule' && ' · rule'}
    </Tag>
  );
}
