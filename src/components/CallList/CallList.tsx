'use client';

import { useState } from 'react';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { EmptyState } from '@/components/ui/EmptyState/EmptyState';
import { Icon } from '@/components/ui/Icon/Icon';
import { SegmentedControl } from '@/components/ui/SegmentedControl/SegmentedControl';
import { SETTINGS } from '@/config';
import { isLive } from '@/lib/calls';
import { useCallCenter } from '@/store/call-center-store';
import type { Call } from '@/types';
import { CallListItem } from './CallListItem';

type Filter = 'all' | 'attention' | 'staff';

const FILTERS: { id: Filter; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'attention', label: 'Attention' },
  { id: 'staff', label: 'With staff' },
];

const MATCHES: Record<Filter, (call: Call) => boolean> = {
  all: () => true,
  attention: (c) => c.status === 'pending' || c.escalation >= SETTINGS.handoffThreshold - 0.15,
  staff: (c) => c.status === 'human',
};

/** Calls waiting for a person first, then by escalation. */
const byUrgency = (a: Call, b: Call) =>
  Number(b.status === 'pending') - Number(a.status === 'pending') || b.escalation - a.escalation;

export function CallList() {
  const [filter, setFilter] = useState<Filter>('all');
  const calls = useCallCenter((s) => s.calls);

  const visible = calls.filter(MATCHES[filter]).sort(byUrgency);
  const liveCount = calls.filter(isLive).length;
  const pendingCount = calls.filter((c) => c.status === 'pending').length;

  return (
    <aside className="flex min-h-0 flex-col overflow-hidden rounded-card border border-line bg-surface">
      <div className="flex flex-col gap-2.5 px-3.5 pt-3.5 pb-2.5">
        <div className="flex items-center gap-2.5">
          <Avatar tone="ink">
            <Icon name="phone" size={15} />
          </Avatar>
          <div className="flex-1 leading-tight">
            <h2 className="text-sm font-bold">Active calls</h2>
            <p className="text-xs text-muted">
              {liveCount} live · {pendingCount} need a person
            </p>
          </div>
        </div>
        <SegmentedControl options={FILTERS} value={filter} onChange={setFilter} stretch />
      </div>

      <div className="flex flex-1 flex-col gap-1.5 overflow-auto px-2.5 pb-2.5">
        {visible.map((call) => (
          <CallListItem key={call.id} call={call} />
        ))}
        {visible.length === 0 && <EmptyState message="No calls match this filter." />}
      </div>
    </aside>
  );
}
