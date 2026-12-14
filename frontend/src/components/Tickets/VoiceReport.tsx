import type { VoiceReport as Report } from '@/lib/tickets';

/** What was heard on the call that made a ticket, and the score on a promise to pay. */
export function VoiceReport({ report }: { report?: Report | null }) {
  if (!report) return null;
  const heard = Object.entries(report.heard ?? {});
  const { credibility, broken_promises: broken } = report;

  return (
    <div className="flex flex-col gap-1 text-xs">
      {report.possibly_resigned && (
        <p className="self-start rounded-md bg-alert-soft px-2 py-1 font-bold text-alert-ink">
          Possibly resigned: check this promise
        </p>
      )}
      {credibility && (
        <>
          <p>
            <span className="font-bold">
              Commitment credibility from voice: {credibility.score?.toFixed(2) ?? 'not scored'}
            </span>{' '}
            <span className="text-muted">0 to 1, check this promise, not a chance of payment</span>
          </p>
          <p className="text-muted">{credibility.reasons.join('; ')}</p>
        </>
      )}
      {heard.length > 0 && (
        <p className="text-muted">
          Heard: {heard.map(([state, seconds]) => `${state} ${seconds} s`).join(', ')}
        </p>
      )}
      {!!broken && <p className="text-muted">On record: {broken} broken promises before</p>}
    </div>
  );
}
