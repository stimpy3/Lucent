import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Icon } from '@/components/ui/Icon/Icon';
import { Tag } from '@/components/ui/Tag/Tag';
import { CUSTOMERS } from '@/data/customers';
import { cn } from '@/lib/cn';
import { ticketGroup } from '@/lib/tickets';
import type { Ticket } from '@/types';

const COLUMNS = 'grid grid-cols-[5rem_minmax(0,1.1fr)_minmax(0,1.6fr)_7.5rem_4.5rem_8rem] gap-3.5';

export interface TicketListProps {
  tickets: Ticket[];
  selectedId: string | null;
  onSelect: (ticketId: string) => void;
}

export function TicketTable({ tickets, selectedId, onSelect }: TicketListProps) {
  return (
    <div className="rounded-card border border-line bg-surface p-1.5">
      <div className={cn(COLUMNS, 'px-2.5 py-2 text-2xs font-bold text-muted')}>
        <span>Ticket</span>
        <span>Customer</span>
        <span>What was promised</span>
        <span>By</span>
        <span>Due</span>
        <span>Status</span>
      </div>
      {tickets.map((ticket) => {
        const customer = CUSTOMERS[ticket.customerId];
        const group = ticketGroup(ticket.group);
        const selected = ticket.id === selectedId;

        return (
          <button
            key={ticket.id}
            type="button"
            onClick={() => onSelect(ticket.id)}
            className={cn(
              COLUMNS,
              'w-full items-center rounded-lg p-2.5 text-left outline-ink hover:outline-1',
              selected && 'bg-ink text-surface',
            )}
          >
            <span className="font-mono text-xs">{ticket.id}</span>
            <span className="flex min-w-0 items-center gap-2.5">
              <Avatar>{customer.initials}</Avatar>
              <span className="min-w-0 leading-tight">
                <span className="block text-body font-bold">{customer.name}</span>
                <span
                  className={cn('block truncate text-xs', selected ? 'text-muted-inverse' : 'text-muted')}
                >
                  {ticket.subject}
                </span>
              </span>
            </span>
            <span className="text-body leading-snug">“{ticket.promise}”</span>
            <span className="flex items-center gap-1.5 text-xs font-semibold whitespace-nowrap">
              {ticket.byAi && <Icon name="spark" size={13} />}
              {ticket.by}
            </span>
            <span className="font-mono text-xs">{ticket.due}</span>
            <span>
              <Tag tone={group.tone}>{group.label}</Tag>
            </span>
          </button>
        );
      })}
    </div>
  );
}
