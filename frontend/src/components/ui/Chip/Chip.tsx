import type { ReactNode } from 'react';
import { cn } from '@/lib/cn';

const TONES = {
  paper: 'bg-surface',
  ink: 'bg-ink text-surface',
  alert: 'bg-alert text-ink',
};

/** A short fact about a person, such as their city or loan type. */
export function Chip({ tone = 'paper', children }: { tone?: keyof typeof TONES; children: ReactNode }) {
  return (
    <span className={cn('rounded-sm px-2 py-1 text-2xs font-bold whitespace-nowrap', TONES[tone])}>
      {children}
    </span>
  );
}
