'use client';

import { Avatar } from '@/components/ui/Avatar/Avatar';
import { EmptyState } from '@/components/ui/EmptyState/EmptyState';
import { Icon } from '@/components/ui/Icon/Icon';
import { SegmentedControl } from '@/components/ui/SegmentedControl/SegmentedControl';
import { cn } from '@/lib/cn';
import { CREDIBILITY, groupOf } from '@/lib/promises';
import { useApp } from '@/store/app-store';
import { GroupSummary } from './GroupSummary';
import { PromiseBoard } from './PromiseBoard';
import { PromiseDetail } from './PromiseDetail';
import { PromiseTable } from './PromiseTable';
import { type PromisesViewMode, usePromiseFilters } from './use-promise-filters';

const VIEWS: { id: PromisesViewMode; label: string }[] = [
  { id: 'table', label: 'Table' },
  { id: 'board', label: 'Board' },
];

export function PromisesView() {
  const promises = useApp((s) => s.promises);
  const filters = usePromiseFilters();
  const { view, group, promiseId } = filters;

  const visible = promises.filter((p) => !group || groupOf(p) === group);
  const selected = promises.find((p) => p.id === promiseId);
  const List = view === 'table' ? PromiseTable : PromiseBoard;

  return (
    <div
      className={cn(
        'grid h-full grid-rows-[minmax(0,1fr)] gap-3',
        selected ? 'grid-cols-[minmax(0,1fr)_25rem]' : 'grid-cols-1',
      )}
    >
      <div className="flex min-w-0 flex-col gap-3 overflow-auto pb-6">
        <div className="flex items-center gap-4 rounded-card border border-line bg-surface px-5 py-4.5">
          <Avatar size="lg" tone="ink">
            <Icon name="inbox" size={19} />
          </Avatar>
          <div className="flex-1">
            <h1 className="text-2xl leading-tight font-extrabold tracking-tight">Promises to pay</h1>
            <p className="text-body text-muted">
              What borrowers said they will pay. {CREDIBILITY}, so none is treated as certain.
            </p>
          </div>
          <SegmentedControl options={VIEWS} value={view} onChange={filters.setView} />
        </div>

        <GroupSummary promises={promises} filters={filters} />

        <div className="flex items-center gap-2.5 px-1 text-xs font-semibold text-muted">
          <span>
            Showing {visible.length} of {promises.length}
          </span>
          {group && (
            <button type="button" onClick={filters.clearFilters} className="font-bold text-accent-text">
              Show all
            </button>
          )}
        </div>

        {visible.length === 0 ? (
          <EmptyState message="No promises match this filter." />
        ) : (
          <List promises={visible} selectedId={promiseId} onSelect={filters.select} />
        )}
      </div>

      {selected && <PromiseDetail promise={selected} onClose={() => filters.select(null)} />}
    </div>
  );
}
