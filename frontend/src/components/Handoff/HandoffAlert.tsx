'use client';

import { HandoffModal } from './HandoffModal';
import { useHandoff } from './use-handoff';

export function HandoffAlert() {
  const handoff = useHandoff();
  return handoff ? <HandoffModal handoff={handoff} /> : null;
}
