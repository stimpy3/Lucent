import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { heardState } from '@/lib/apply-record';
import { RESIGNED_REASON } from '@/lib/states';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import type { DeskCall, State } from '@/types/desk';

const RULE_REASONS: Partial<Record<State, string>> = {
  stressed: 'More energy than at the start of the call',
  resigned: RESIGNED_REASON,
};

export function StateCard({ call }: { call: DeskCall }) {
  const heard = call.records.findLast((r) => r.speech);
  const last = call.records.at(-1);
  const silentNow = last?.speech === false;
  const badAudio = last?.speech === false && last.skipped === 'poor audio';
  const state = heard?.speech ? heardState(heard) : null;
  // A state the rules added: the model's confidence is about its own reading, not this.
  // The reason is said in plain words here; the Dev page shows the rule's numbers (brief.why).
  const added = heard?.speech && state !== heard.reading.state;
  const rule = added ? ((state && RULE_REASONS[state]) ?? heard.brief?.why) : undefined;

  return (
    <Card>
      <CardHeader icon="user" title="Borrower sounds" subtitle="From the voice only">
        {silentNow && (
          <span className="text-2xs text-muted">{badAudio ? 'poor audio: no pressure' : 'quiet now'}</span>
        )}
      </CardHeader>
      <CardBody>
        {heard?.speech && state ? (
          <>
            <div className="flex items-center gap-2">
              <StateTag state={state} />
              <span className={rule ? 'text-xs text-muted' : 'font-mono text-xs text-muted'}>
                {rule ?? `${Math.round(heard.reading.confidence * 100)}% confidence`}
              </span>
            </div>
            {rule && (
              <p className="text-2xs text-muted">From a rule on their own normal, not from the model.</p>
            )}
          </>
        ) : (
          <p className="text-xs text-muted">Nobody has spoken yet.</p>
        )}
      </CardBody>
    </Card>
  );
}
