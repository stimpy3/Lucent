import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { cn } from '@/lib/cn';
import { LATENCY_BUDGET_MS, summarise } from '@/lib/latency';
import type { DeskCall } from '@/types/desk';

/** Time to process one update. Only live calls are measured. */
export function LatencyCard({ call }: { call: DeskCall }) {
  const times = call.records.flatMap((r) => (r.speech && r.ms !== null ? [r.ms] : []));
  const summary = summarise(times);

  return (
    <Card>
      <CardHeader icon="clock" title="Update time" subtitle={`Target: under ${LATENCY_BUDGET_MS} ms`} />
      <CardBody>
        {summary ? (
          <dl className="flex gap-4">
            {(
              [
                ['Last', summary.last],
                ['Median', summary.median],
                ['95th', summary.p95],
              ] as const
            ).map(([label, ms]) => (
              <div key={label}>
                <dt className="text-2xs text-muted">{label}</dt>
                <dd className={cn('font-mono text-sm font-bold', ms > LATENCY_BUDGET_MS && 'text-warn')}>
                  {ms} ms
                </dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="text-xs text-muted">
            Not measured{call.source === 'replay' && ' on scripted calls'}.
          </p>
        )}
      </CardBody>
    </Card>
  );
}
