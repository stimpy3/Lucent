import type { ReactNode } from 'react';
import { cn } from '@/lib/cn';

const TONES = {
  neutral: 'bg-surface-sunken text-ink-subtle',
  accent: 'bg-accent-soft text-accent-ink',
  alert: 'bg-alert text-ink',
  ink: 'bg-ink text-surface',
  outline: 'text-ink ring-1 ring-ink ring-inset',
  danger: 'bg-distressed text-surface',
  calm: 'bg-calm-soft text-calm-ink',
  stressed: 'bg-stressed-soft text-stressed-ink',
  angry: 'bg-angry-soft text-angry-ink',
  distressed: 'bg-distressed-soft text-distressed-ink',
  resigned: 'bg-resigned-soft text-resigned-ink',
};

export type TagTone = keyof typeof TONES;

interface TagProps {
  tone?: TagTone;
  dot?: boolean;
  children: ReactNode;
}

export function Tag({ tone = 'neutral', dot, children }: TagProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.25 rounded-full px-2.5 py-1.25 text-2xs leading-none font-bold whitespace-nowrap',
        TONES[tone],
      )}
    >
      {dot && <span className="size-1.5 rounded-full bg-current" />}
      {children}
    </span>
  );
}
