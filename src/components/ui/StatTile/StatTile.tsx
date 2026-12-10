import { Icon } from '@/components/ui/Icon/Icon';
import type { IconName } from '@/components/ui/Icon/paths';
import { cn } from '@/lib/cn';

interface StatTileProps {
  icon: IconName;
  label: string;
  value: string | number;
  detail: string;
  highlight?: boolean;
}

export function StatTile({ icon, label, value, detail, highlight }: StatTileProps) {
  const subtle = highlight ? 'text-muted-inverse' : 'text-muted';

  return (
    <div
      className={cn(
        'flex min-w-0 flex-col gap-2.5 rounded-card border px-4 py-3.5',
        highlight ? 'border-ink bg-ink text-surface' : 'border-line bg-surface',
      )}
    >
      <div className="flex items-center gap-2">
        <span
          className={cn(
            'grid size-7 place-items-center rounded-full',
            highlight ? 'bg-accent text-ink' : 'bg-ink text-surface',
          )}
        >
          <Icon name={icon} size={14} />
        </span>
        <span className={cn('text-xs font-semibold', subtle)}>{label}</span>
      </div>
      <div className="flex items-baseline gap-2">
        <span className="text-figure leading-none font-extrabold tracking-tighter">{value}</span>
        <span className={cn('text-xs', subtle)}>{detail}</span>
      </div>
    </div>
  );
}
