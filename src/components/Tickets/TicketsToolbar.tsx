import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Icon } from '@/components/ui/Icon/Icon';
import { SegmentedControl } from '@/components/ui/SegmentedControl/SegmentedControl';
import type { TicketFilters, TicketsViewMode } from './use-ticket-filters';

const VIEWS: { id: TicketsViewMode; label: string }[] = [
  { id: 'table', label: 'Table' },
  { id: 'board', label: 'Board' },
];

export function TicketsToolbar({ filters }: { filters: TicketFilters }) {
  return (
    <div className="flex items-center gap-4 rounded-card border border-line bg-surface px-5 py-4.5">
      <Avatar size="lg" tone="ink">
        <Icon name="inbox" size={19} />
      </Avatar>
      <div className="flex-1">
        <h1 className="text-2xl leading-tight font-extrabold tracking-tight">Open tickets</h1>
        <p className="text-body text-muted">
          Whenever Ava or a specialist tells a customer “I&apos;ll get back to you”, the promise stays here
          until someone closes it.
        </p>
      </div>
      <label className="flex cursor-pointer items-center gap-2 text-xs font-semibold whitespace-nowrap">
        <input
          type="checkbox"
          checked={filters.onlyAi}
          onChange={(event) => filters.setOnlyAi(event.target.checked)}
          className="accent-ink"
        />
        Only Ava&apos;s promises
      </label>
      <SegmentedControl options={VIEWS} value={filters.view} onChange={filters.setView} />
    </div>
  );
}
