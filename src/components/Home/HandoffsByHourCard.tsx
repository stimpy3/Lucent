import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { HANDOFFS_BY_HOUR } from '@/data/team';
import { cn } from '@/lib/cn';

const FIRST_HOUR = 8;
const MAX_BAR_PX = 88;

export function HandoffsByHourCard() {
  const peak = Math.max(...HANDOFFS_BY_HOUR);

  return (
    <Card>
      <CardHeader icon="chart" title="Handoffs by hour">
        <span className="font-mono text-xs text-muted">08–14h</span>
      </CardHeader>
      <CardBody>
        <div className="flex h-24 items-end gap-1.5">
          {HANDOFFS_BY_HOUR.map((count, i) => (
            <div key={i} className="flex h-full flex-1 flex-col items-center justify-end gap-1">
              <span className="font-mono text-2xs text-muted">{count}</span>
              <div
                className={cn(
                  'w-full rounded-t-sm',
                  i === HANDOFFS_BY_HOUR.length - 1 ? 'bg-ink' : 'bg-accent',
                )}
                style={{ height: Math.round((count / peak) * MAX_BAR_PX) }}
              />
              <span className="text-2xs text-muted">{String(FIRST_HOUR + i).padStart(2, '0')}</span>
            </div>
          ))}
        </div>
      </CardBody>
    </Card>
  );
}
