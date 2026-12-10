import { cn } from '@/lib/cn';
import { DISTRESS_LINE } from '@/lib/distress';

/** How near a call is to a person: a bar from 0 to 1 with a tick at the line. */
export function EscalationBar({ value, locked }: { value: number | null; locked: boolean }) {
  const high = locked || (value !== null && value >= DISTRESS_LINE);

  return (
    <div className="flex items-center gap-2.5">
      <div className="relative h-1.5 flex-1 rounded-full bg-track">
        <div
          className={cn('h-full rounded-full', high ? 'bg-alert' : 'bg-accent-strong')}
          style={{ width: `${(value ?? 0) * 100}%` }}
        />
        <span className="absolute -top-0.5 h-2.5 w-0.5 bg-ink" style={{ left: `${DISTRESS_LINE * 100}%` }} />
      </div>
      <span className="w-8 font-mono text-xs">{value === null ? '–' : value.toFixed(2)}</span>
    </div>
  );
}
