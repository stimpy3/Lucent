import { CallChart } from '@/components/Talk/CallChart';
import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';

/** What the backend did with one reply. */
export interface Flow {
  heard: string;
  /** What the reply model took it to mean; null when it was not judged. */
  read_as: string | null;
  /** The LangGraph boxes this turn went through; empty when the handoff was chosen outside the graph. */
  path: string[];
  line: string;
  why: string;
  handoff: boolean;
  /** Dodges since they last answered; the evasive flag shows at 3. */
  unanswered: number;
  /** Replies in a row that reached no new step; 3 brings the last question. */
  stuck: number;
}

/** Where the call is, with the route the last reply took. */
export function CallFlow({ flow, now }: { flow: Flow | null; now: string }) {
  return (
    <Card>
      <CardHeader
        icon="workflow"
        title="Where the call is"
        subtitle="Rules pick the step, not a model"
        iconClass={flow ? 'text-accent-strong' : undefined}
        pulse={flow ? `${flow.line} ${flow.stuck} ${flow.heard}` : undefined}
      >
        <Tag>{now}</Tag>
      </CardHeader>
      <CardBody className="gap-2.5 text-xs">
        <CallChart flow={flow} />
        <div className="grid grid-cols-2 gap-2">
          {(
            [
              ['Not answered', flow?.unanswered ?? 0, 'flags evasive'],
              ['No progress', flow?.stuck ?? 0, 'last question'],
            ] as const
          ).map(([name, count, then]) => (
            <p
              key={name}
              className={cn(
                'rounded-lg border px-2 py-1.5',
                count >= 3 ? 'border-alert bg-alert-soft' : 'border-line',
              )}
            >
              <span className="font-mono text-sm font-bold">{Math.min(count, 3)} / 3</span>{' '}
              <span className="font-semibold">{name}</span>
              <span className="text-muted"> · at 3: {then}</span>
            </p>
          ))}
        </div>
      </CardBody>
    </Card>
  );
}
