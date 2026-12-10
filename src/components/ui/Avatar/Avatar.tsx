import type { ReactNode } from 'react';
import { cn } from '@/lib/cn';

const SIZES = {
  xs: 'size-6.5 text-2xs',
  sm: 'size-7.5 text-2xs',
  md: 'size-8.5 text-xs',
  lg: 'size-10.5 text-sm',
  xl: 'size-12 text-base',
  '2xl': 'size-16 text-title',
};

const TONES = {
  soft: 'bg-accent-soft text-ink',
  accent: 'bg-accent text-ink',
  ink: 'bg-ink text-surface',
  brand: 'bg-ink text-accent',
  alert: 'bg-alert text-ink',
  white: 'bg-surface text-ink',
};

export type AvatarTone = keyof typeof TONES;

interface AvatarProps {
  size?: keyof typeof SIZES;
  tone?: AvatarTone;
  className?: string;
  /** Initials or an icon. */
  children: ReactNode;
}

export function Avatar({ size = 'sm', tone = 'soft', className, children }: AvatarProps) {
  return (
    <div
      className={cn(
        'grid flex-none place-items-center rounded-full font-extrabold',
        SIZES[size],
        TONES[tone],
        className,
      )}
    >
      {children}
    </div>
  );
}
