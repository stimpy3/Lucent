import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';
import { clock, currentAction } from '@/lib/desk';
import { ALL_ACTIONS, ESCALATION } from '@/lib/guard';
import type { DeskCall } from '@/types/desk';

/** Why the greyed-out actions cannot be used right now. */
function lockReason(call: DeskCall) {
  if (call.latchedAt !== null) return `Locked at ${clock(call.latchedAt)}: only a person from here on.`;
  if (call.noPressure) return 'Vulnerable borrower: no pressure on any call.';
  if (call.records.every((r) => !r.speech)) return 'Waiting for the borrower to speak.';
  return 'Pressure opens only after 3 calm, confident readings in a row.';
}

/** All six actions, always listed: the one in force, and which are not allowed. */
export function ActionCard({ call }: { call: DeskCall }) {
  const current = currentAction(call);
  const someBlocked = ALL_ACTIONS.some((a) => !call.allowed.includes(a));

  return (
    <Card>
      <CardHeader icon="spark" title="Action" subtitle="Chosen by the safety latch" />
      <CardBody className="gap-2">
        <div className="grid grid-cols-2 gap-1.5">
          {ALL_ACTIONS.map((action) => {
            const allowed = call.allowed.includes(action);
            return (
              <div
                key={action}
                className={cn(
                  'flex flex-col items-start gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-semibold',
                  action === current ? 'border-ink bg-ink text-surface' : 'border-line',
                  !allowed && 'bg-surface-sunken text-muted line-through',
                )}
              >
                <span className="first-letter:uppercase">{action}</span>
                {ESCALATION.includes(action) && <Tag tone={allowed ? 'accent' : 'neutral'}>pressure</Tag>}
              </div>
            );
          })}
        </div>
        {someBlocked && <p className="text-xs text-muted">{lockReason(call)}</p>}
      </CardBody>
    </Card>
  );
}
