import { useEffect, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { Card } from '@/components/ui/Card/Card';
import { Facts } from '@/components/ui/Facts/Facts';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { day, groupOf, type TicketWithHistory } from '@/lib/tickets';
import { VoiceReport } from './VoiceReport';

const WHAT = { made: 'Made', updated: 'Updated', closed: 'Closed' };

interface TicketDetailProps {
  ticket: TicketWithHistory;
  onClose: () => void;
  onHide: () => void;
}

export function TicketDetail({ ticket, onClose, onHide }: TicketDetailProps) {
  const { label, tone } = groupOf(ticket);
  /** A closed ticket cannot be reopened, so closing takes a second click. */
  const [sure, setSure] = useState(false);
  useEffect(() => {
    if (!sure) return;
    const timer = setTimeout(() => setSure(false), 4000);
    return () => clearTimeout(timer);
  }, [sure]);

  return (
    <aside
      aria-label={`Ticket ${ticket.number}`}
      className="enter flex min-h-0 flex-col gap-3 overflow-y-auto"
    >
      <Card icon="inbox" title={ticket.label} subtitle={`Ticket ${ticket.number} · ${ticket.borrower_name}`}>
        <div className="flex flex-wrap gap-1.5">
          <Tag tone={tone}>{label}</Tag>
          {ticket.sample && <Tag tone="outline">Sample</Tag>}
        </div>
        <Facts
          facts={[
            ['Close by', day(ticket.close_by)],
            ['Next', ticket.status === 'closed' ? 'nothing, it is closed' : ticket.next],
            ['Amount', `₹${ticket.amount.toLocaleString('en-IN')}`],
            ['They said', ticket.words && `“${ticket.words}”`],
          ]}
        />
        {ticket.state && (
          <div className="flex items-center gap-2 text-xs text-muted">
            They sounded <StateTag state={ticket.state} />
          </div>
        )}
        <div className="flex gap-2 pt-1">
          {ticket.status !== 'closed' && (
            <Button
              size="sm"
              variant={sure ? 'alert' : 'primary'}
              onClick={() => {
                if (!sure) return setSure(true);
                setSure(false);
                onClose();
              }}
            >
              {sure ? 'Confirm: close it' : 'Close ticket'}
            </Button>
          )}
          <Button size="sm" variant="outline" onClick={onHide}>
            Hide details
          </Button>
        </div>
      </Card>

      <Card icon="clock" title="History" subtitle="Newest first">
        <ol className="flex flex-col gap-3 text-xs">
          {ticket.events.toReversed().map((event) => (
            <li key={event.at + event.what}>
              <p>
                <span className="font-bold">{WHAT[event.what]}</span>{' '}
                <span className="text-muted">{day(event.at)}</span>
              </p>
              {event.what !== 'closed' && <p className="text-muted">Close by {day(event.close_by)}</p>}
              {event.words && <p>“{event.words}”</p>}
              {event.reason && <p>Handed to a person: {event.reason}</p>}
              <VoiceReport report={event.report} />
            </li>
          ))}
        </ol>
      </Card>
    </aside>
  );
}
