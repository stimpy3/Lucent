import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';
import { day, GROUPS, groupOf, isLate } from '@/lib/tickets';
import type { TicketListProps } from './TicketTable';

/** The same tickets as the table, one column for each status. */
export function TicketBoard({ tickets, chosen, onChoose }: TicketListProps) {
  return (
    <div className="grid min-h-0 flex-1 grid-cols-[repeat(5,minmax(8.5rem,1fr))] gap-2 overflow-auto">
      {GROUPS.map(({ id, label, tone }) => {
        const column = tickets.filter((ticket) => groupOf(ticket).id === id);
        return (
          <section
            key={id}
            aria-label={label}
            className="flex flex-col gap-2 rounded-card bg-surface-sunken p-2"
          >
            <h2 className="flex items-center justify-between">
              <Tag tone={tone}>{label}</Tag>
              <span className="font-mono text-xs text-muted">{column.length}</span>
            </h2>
            {column.map((ticket) => (
              <button
                key={ticket.number}
                type="button"
                data-ticket={ticket.number}
                aria-pressed={ticket.number === chosen}
                onClick={() => onChoose(ticket.number)}
                className={cn(
                  'flex flex-col gap-1 rounded-control border bg-surface p-2.5 text-left text-xs',
                  ticket.number === chosen ? 'border-ink' : 'border-transparent hover:border-line',
                )}
              >
                <span className="text-2xs text-muted">
                  {ticket.number}
                  {ticket.sample && ' · sample'}
                </span>
                <span className="font-bold">{ticket.borrower_name}</span>
                <span>{ticket.label}</span>
                <span className={isLate(ticket) ? 'font-bold text-alert-ink' : 'text-muted'}>
                  {day(ticket.close_by)}
                  {isLate(ticket) && ' · late'}
                </span>
              </button>
            ))}
          </section>
        );
      })}
    </div>
  );
}
