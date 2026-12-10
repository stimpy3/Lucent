import type { ReactNode } from 'react';
import { Icon } from '@/components/ui/Icon/Icon';
import type { IconName } from '@/components/ui/Icon/paths';
import { cn } from '@/lib/cn';

const TONES = {
  ink: 'bg-ink text-surface',
  accent: 'bg-accent-soft text-accent-ink-deep',
  alert: 'bg-alert text-alert-ink',
};

interface BannerProps {
  tone: keyof typeof TONES;
  icon?: IconName;
  /** Short text at the right-hand end. */
  note?: string;
  children: ReactNode;
}

/** A full-width notice inside a panel. */
export function Banner({ tone, icon, note, children }: BannerProps) {
  return (
    <div className={cn('flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-body', TONES[tone])}>
      {icon && (
        <span className="grid size-6.5 flex-none place-items-center rounded-full bg-accent text-ink">
          <Icon name={icon} size={14} />
        </span>
      )}
      <span className="flex-1 font-semibold">{children}</span>
      {note && <span className="text-xs text-muted-inverse">{note}</span>}
    </div>
  );
}
