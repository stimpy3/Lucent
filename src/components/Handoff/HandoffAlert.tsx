'use client';

import { SETTINGS } from '@/config';
import { HandoffCorner } from './HandoffCorner';
import { HandoffModal } from './HandoffModal';
import { useHandoff } from './use-handoff';

export function HandoffAlert() {
  const handoff = useHandoff();
  if (!handoff) return null;

  const Alert = SETTINGS.handoffStyle === 'corner' ? HandoffCorner : HandoffModal;
  return <Alert handoff={handoff} />;
}
