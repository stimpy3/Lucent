import { SETTINGS } from '@/config';
import { cn } from '@/lib/cn';

const SIZES = { xs: 'h-1', sm: 'h-1.5', lg: 'h-2.5' };

interface MeterProps {
  /** 0 to 1. */
  value: number;
  label?: string;
  /** Calm is good news, so it never turns orange. */
  calm?: boolean;
  showThreshold?: boolean;
  showValue?: boolean;
  size?: keyof typeof SIZES;
}

function fillColor(value: number, calm?: boolean) {
  if (calm) return 'bg-calm';
  if (value >= SETTINGS.handoffThreshold) return 'bg-alert';
  if (value >= SETTINGS.handoffThreshold - 0.15) return 'bg-accent-strong';
  return 'bg-accent-hover';
}

const percent = (value: number) => `${Math.round(value * 100)}%`;

export function Meter({ value, label, calm, showThreshold, showValue = true, size = 'sm' }: MeterProps) {
  const clamped = Math.max(0, Math.min(1, value));

  return (
    <div className="flex w-full min-w-0 items-center gap-2">
      {label && <span className="w-21 flex-none text-body">{label}</span>}
      <div className={cn('relative flex-1 overflow-hidden rounded-sm bg-track', SIZES[size])}>
        <div
          className={cn(
            'absolute inset-y-0 left-0 rounded-sm transition-[width] duration-900',
            fillColor(clamped, calm),
          )}
          style={{ width: percent(clamped) }}
        />
        {showThreshold && (
          <div
            className="absolute inset-y-0 w-0.5 bg-ink"
            style={{ left: percent(SETTINGS.handoffThreshold) }}
          />
        )}
      </div>
      {showValue && <span className="w-7.5 text-right font-mono text-xs">{clamped.toFixed(2)}</span>}
    </div>
  );
}
