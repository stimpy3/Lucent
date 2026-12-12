import { Card } from '@/components/ui/Card/Card';
import { Tag } from '@/components/ui/Tag/Tag';
import { closeBy, type Ticket } from '@/lib/tickets';
import { Facts } from './RightPane';

/** What the call ended in. `ticket`: undefined = not ended yet, null = it could not be saved. */
export function TicketCard({ ticket }: { ticket?: Ticket | null }) {
  if (!ticket)
    return (
      <Card icon="inbox" title="Ticket" subtitle={ticket === null ? 'Not saved' : 'Every call ends in one'}>
        <p className="text-xs text-muted">
          {ticket === null
            ? 'The ticket was not saved. Is the database running?'
            : 'It shows here when the call ends.'}
        </p>
      </Card>
    );

  return (
    <Card icon="inbox" title={ticket.label} subtitle={`Ticket ${ticket.number}`}>
      <div className="flex flex-wrap gap-1.5">
        <Tag tone={ticket.status === 'needs person' ? 'alert' : 'neutral'}>
          {{ open: 'Open', 'needs person': 'Needs a person', closed: 'Closed' }[ticket.status]}
        </Tag>
        {ticket.sample ? (
          <Tag tone="outline">Sample</Tag>
        ) : (
          <Tag tone="accent">{ticket.new ? 'New' : 'Updated'}</Tag>
        )}
      </div>
      <Facts
        facts={[
          ['Close by', closeBy(ticket)],
          ['Next', ticket.next],
          ['They said', ticket.words && `“${ticket.words}”`],
        ]}
      />
    </Card>
  );
}
