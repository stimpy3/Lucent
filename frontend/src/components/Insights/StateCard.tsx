import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import type { DeskCall } from '@/types/desk';

export function StateCard({ call }: { call: DeskCall }) {
  const heard = call.records.findLast((r) => r.speech);
  const silentNow = call.records.at(-1)?.speech === false;

  return (
    <Card>
      <CardHeader icon="user" title="Borrower sounds" subtitle="From the voice only">
        {silentNow && <span className="text-2xs text-muted">quiet now</span>}
      </CardHeader>
      <CardBody>
        {heard ? (
          <div className="flex items-center gap-2">
            <StateTag state={heard.reading.state} />
            <span className="font-mono text-xs text-muted">
              {Math.round(heard.reading.confidence * 100)}% confidence
            </span>
          </div>
        ) : (
          <p className="text-xs text-muted">Nobody has spoken yet.</p>
        )}
      </CardBody>
    </Card>
  );
}
