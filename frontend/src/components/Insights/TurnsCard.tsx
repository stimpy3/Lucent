import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import type { DeskCall } from '@/types/desk';
import { TurnList } from './TurnList';

export function TurnsCard({ call }: { call: DeskCall }) {
  return (
    <Card>
      <CardHeader icon="clock" title="Turns" subtitle="One state for each thing said" />
      <CardBody>
        {call.turns.length > 0 ? (
          <TurnList call={call} />
        ) : (
          <p className="text-xs text-muted">No finished turn yet.</p>
        )}
      </CardBody>
    </Card>
  );
}
