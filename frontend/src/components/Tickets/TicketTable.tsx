import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';
import { day, groupOf, isLate, type TicketWithHistory } from '@/lib/tickets';

const CELL = 'border-t border-line-soft px-2 py-2.5 text-left';

export interface TicketListProps {
  tickets: TicketWithHistory[];
  chosen: number | null;
  onChoose: (number: number) => void;
}

export function TicketTable({ tickets, chosen, onChoose }: TicketListProps) {
  return (
    <div className="min-h-0 overflow-auto">
      <table className="w-full text-xs">
        <thead className="text-2xs text-muted">
          <tr>
            {['Ticket', 'Borrower', 'Type', 'Close by', 'Status'].map((name) => (
              <th key={name} scope="col" className="px-2 pb-2 text-left font-bold">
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
                  ticket.number === chosen ? 'bg-accent-soft' : 'hover:bg-surface-sunken',
                )}
              >
                <td className={CELL}>
                  {/* The row takes the click; the button is for the keyboard. */}
                  <button
                    type="button"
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
