import { TICKET_GROUPS } from '@/data/tickets';
import { cn } from '@/lib/cn';
import type { Ticket, TicketGroup } from '@/types';
import type { TicketFilters } from './use-ticket-filters';

const RINGS: Record<TicketGroup, string> = {
  overdue: 'border-alert',
  today: 'border-accent',
  upcoming: 'border-calm',
  waiting: 'border-line',
};

export function GroupSummary({ tickets, filters }: { tickets: Ticket[]; filters: TicketFilters }) {
  return (
    <div className="grid flex-none grid-cols-4 gap-3">
      {TICKET_GROUPS.map(({ id, label }) => {
        const active = filters.group === id;
        const idle = id === 'overdue' ? 'border-alert bg-alert-soft' : 'border-line bg-surface';

        return (
          <button
            key={id}
            type="button"
            onClick={() => filters.toggleGroup(id)}
            className={cn(
              'flex items-center gap-3 rounded-card border px-4 py-3.5 text-left',
              active ? 'border-ink bg-ink text-surface' : idle,
            )}
          >
            <span
              className={cn(
                'grid size-11 place-items-center rounded-full border-2 text-lg font-extrabold',
                RINGS[id],
              )}
            >
              {tickets.filter((t) => t.group === id).length}
            </span>
            <span className="leading-tight">
              <span className="block text-sm font-bold">{label}</span>
              <span className={cn('block text-xs', active ? 'text-muted-inverse' : 'text-muted')}>
                {active ? 'Filtering · click to clear' : 'Click to filter'}
              </span>
            </span>
          </button>
        );
      })}
    </div>
  );
}
