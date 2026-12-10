'use client';

import { EmptyState } from '@/components/ui/EmptyState/EmptyState';
import { cn } from '@/lib/cn';
import { useCallCenter } from '@/store/call-center-store';
import { GroupSummary } from './GroupSummary';
import { TicketBoard } from './TicketBoard';
import { TicketDetail } from './TicketDetail';
import { TicketTable } from './TicketTable';
import { TicketsToolbar } from './TicketsToolbar';
import { useTicketFilters } from './use-ticket-filters';

export function TicketsView() {
  const tickets = useCallCenter((s) => s.tickets);
  const filters = useTicketFilters();
  const { view, group, onlyAi, ticketId } = filters;

  const visible = tickets.filter((t) => (!group || t.group === group) && (!onlyAi || t.byAi));
  const selected = tickets.find((t) => t.id === ticketId);
  const groupLabel = group ? ` · ${group === 'today' ? 'due today' : group}` : '';

  return (
    <div
      className={cn(
        'grid h-full grid-rows-[minmax(0,1fr)] gap-3',
        selected ? 'grid-cols-[minmax(0,1fr)_25rem]' : 'grid-cols-1',
      )}
    >
      <div className="flex min-w-0 flex-col gap-3 overflow-auto pb-6">
        <TicketsToolbar filters={filters} />
        <GroupSummary tickets={tickets} filters={filters} />

        <div className="flex items-center gap-2.5 px-1 text-xs font-semibold text-muted">
          <span>
            Showing {visible.length} of {tickets.length}
            {groupLabel}
          </span>
          {(group || onlyAi) && (
            <button type="button" onClick={filters.clearFilters} className="font-bold text-accent-text">
              Show all
            </button>
          )}
        </div>

        {visible.length === 0 ? (
          <EmptyState message="No open tickets match these filters." />
        ) : view === 'table' ? (
          <TicketTable tickets={visible} selectedId={ticketId} onSelect={filters.selectTicket} />
        ) : (
          <TicketBoard tickets={visible} selectedId={ticketId} onSelect={filters.selectTicket} />
        )}
      </div>

      {selected && <TicketDetail ticket={selected} onClose={() => filters.selectTicket(null)} />}
    </div>
  );
}
