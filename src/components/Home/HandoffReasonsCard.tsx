import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { HANDOFF_REASONS } from '@/data/team';

export function HandoffReasonsCard() {
  const largest = Math.max(...HANDOFF_REASONS.map((r) => r.count));
  const total = HANDOFF_REASONS.reduce((sum, r) => sum + r.count, 0);

  return (
    <Card>
      <CardHeader icon="alert" title="Why calls were handed off today">
        <span className="font-mono text-xs text-muted">{total} handoffs</span>
      </CardHeader>
      <CardBody>
        <div className="grid grid-cols-5 gap-2.5">
          {HANDOFF_REASONS.map((reason) => (
            <div key={reason.label} className="flex flex-col gap-2.5 rounded-lg border border-line p-3">
              <span className="text-figure-sm leading-none font-extrabold tracking-tighter">
                {reason.count}
              </span>
              <span className="min-h-8.5 text-body leading-snug">{reason.label}</span>
              <div className="h-1.5 rounded-sm bg-track">
                <div
                  className="h-full rounded-sm bg-ink"
                  style={{ width: `${Math.round((reason.count / largest) * 100)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </CardBody>
    </Card>
  );
}
