import { Avatar } from '@/components/ui/Avatar/Avatar';
import { CUSTOMERS } from '@/data/customers';
import { TICKET_GROUPS } from '@/data/tickets';
import { cn } from '@/lib/cn';
import type { TicketGroup } from '@/types';
import type { TicketListProps } from './TicketTable';

const DOTS: Record<TicketGroup, string> = {
  overdue: 'bg-alert',
  today: 'bg-accent',
  upcoming: 'bg-calm',
  waiting: 'bg-line',
};

export function TicketBoard({ tickets, selectedId, onSelect }: TicketListProps) {
  return (
    <div className="grid grid-cols-[repeat(4,minmax(13.75rem,1fr))] items-start gap-3">
      {TICKET_GROUPS.map(({ id, label }) => {
        const column = tickets.filter((t) => t.group === id);
        return (
          <div
            key={id}
            className="flex flex-col gap-2 rounded-card border border-line-soft bg-surface-soft p-2.5"
          >
            <div className="flex items-center gap-2 px-1 pt-0.5 pb-1">
              <span className={cn('size-2.5 rounded-full', DOTS[id])} />
              <h2 className="flex-1 text-body font-bold">{label}</h2>
              <span className="font-mono text-xs text-muted">{column.length}</span>
            </div>

            {column.map((ticket) => {
              const customer = CUSTOMERS[ticket.customerId];
              const selected = ticket.id === selectedId;
              const secondary = selected ? 'text-muted-inverse' : 'text-muted';

              return (
                <button
                  key={ticket.id}
                  type="button"
                  onClick={() => onSelect(ticket.id)}
                  className={cn(
                    'flex flex-col gap-2 rounded-lg border border-line p-3 text-left hover:border-ink',
                    selected ? 'bg-ink text-surface' : 'bg-surface',
                  )}
                >
                  <span className={cn('flex w-full justify-between font-mono text-2xs', secondary)}>
                    <span>{ticket.id}</span>
                    <span>Due {ticket.due}</span>
                  </span>
                  <span className="flex items-center gap-2">
                    <Avatar size="xs">{customer.initials}</Avatar>
                    <span className="text-sm font-bold">{customer.name}</span>
                  </span>
                  <span className="text-body leading-snug">“{ticket.promise}”</span>
                  <span className={cn('text-2xs font-semibold', secondary)}>
                    {ticket.by} · {ticket.subject}
                  </span>
                </button>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}
