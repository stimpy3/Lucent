import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';
import { day, groupOf, isLate, type TicketWithHistory } from '@/lib/tickets';

/** A row is one soft pill, so the ends of the first and last cells are rounded. */
const CELL = 'px-3 py-2.5 text-left first:rounded-l-full last:rounded-r-full';

export interface TicketListProps {
  tickets: TicketWithHistory[];
  chosen: number | null;
  /** Called with a ticket's number to show it. */
  onChoose: (number: number) => void;
}

export function TicketTable({ tickets, chosen, onChoose }: TicketListProps) {
  return (
    <div className="min-h-0 overflow-auto">
      <table className="w-full border-separate border-spacing-y-1.5 text-xs">
        <thead className="sticky top-0 z-10 bg-surface text-2xs text-muted">
          <tr>
            {['Ticket', 'Borrower', 'Type', 'Close by', 'Status'].map((name) => (
              <th key={name} scope="col" className="px-3 pb-1 text-left font-bold">
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {tickets.map((ticket) => {
            const { label, tone } = groupOf(ticket);
            return (
              <tr
                key={ticket.number}
                onClick={() => onChoose(ticket.number)}
                className={cn(
                  'cursor-pointer',
                  ticket.number === chosen ? 'bg-accent-soft' : 'bg-surface-soft hover:bg-surface-sunken',
                )}
              >
                <td className={CELL}>
                  {/* The row takes the click; the button is for the keyboard. */}
                  <button
                    type="button"
                    data-ticket={ticket.number}
                    aria-pressed={ticket.number === chosen}
                    className="font-mono underline"
                  >
                    {ticket.number}
                  </button>
                </td>
                <td className={CELL}>
                  <span className="mr-2 font-bold">{ticket.borrower_name}</span>
                  {ticket.sample && <span className="text-2xs text-muted">sample</span>}
                </td>
                <td className={CELL}>{ticket.label}</td>
                <td className={cn(CELL, 'whitespace-nowrap', isLate(ticket) && 'font-bold text-alert-ink')}>
                  {day(ticket.close_by)}
                  {isLate(ticket) && ' · late'}
                </td>
                <td className={CELL}>
                  <Tag tone={tone}>{label}</Tag>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
