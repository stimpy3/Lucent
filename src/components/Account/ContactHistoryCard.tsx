import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import type { Borrower } from '@/data/borrowers';
import { isOnTheLine } from '@/lib/desk';
import type { DeskCall, State } from '@/types/desk';

interface Row {
  date: string;
  channel: string;
  summary: string;
  state: State | null;
}

export function ContactHistoryCard({ borrower, calls }: { borrower: Borrower; calls: DeskCall[] }) {
  const today: Row[] = calls
    .filter((c) => c.borrowerId === borrower.id)
    .map((c) => ({
      date: 'Today',
      channel: `Voice call · ${c.id}`,
      summary: c.latched ? 'Locked to a person.' : isOnTheLine(c) ? 'In progress.' : 'Ended.',
      state: c.state,
    }));

  return (
    <Card>
      <CardHeader icon="message" title="Contact history" subtitle="How the borrower sounded, latest first" />
      <CardBody className="gap-0">
        {[...today, ...borrower.history].map((entry) => (
          <div
            key={`${entry.date}-${entry.channel}`}
            className="grid grid-cols-[4rem_minmax(0,1fr)_9rem] items-center gap-4 border-t border-track py-3"
          >
            <span className="font-mono text-2xs text-muted">{entry.date}</span>
            <div className="min-w-0 leading-snug">
              <div className="text-2xs font-bold text-accent-text">{entry.channel}</div>
              <div className="text-body">{entry.summary}</div>
            </div>
            <span>{entry.state && <StateTag state={entry.state} />}</span>
          </div>
        ))}
      </CardBody>
    </Card>
  );
}
