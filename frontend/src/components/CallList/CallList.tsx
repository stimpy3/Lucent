'use client';

import { useState } from 'react';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button } from '@/components/ui/Button/Button';
import { EmptyState } from '@/components/ui/EmptyState/EmptyState';
import { Icon } from '@/components/ui/Icon/Icon';
import { SegmentedControl } from '@/components/ui/SegmentedControl/SegmentedControl';
import { byUrgency, isOnTheLine, needsPerson } from '@/lib/desk';
import { useDesk } from '@/store/desk-store';
import type { DeskCall } from '@/types/desk';
import { MatchedPairButton } from '@/components/Insights/MatchedPair';
import { CallListItem } from './CallListItem';

type Filter = 'all' | 'attention' | 'staff';

const FILTERS: { id: Filter; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'attention', label: 'Needs human' },
  { id: 'staff', label: 'With staff' },
];

const MATCHES: Record<Filter, (call: DeskCall) => boolean> = {
  all: () => true,
  attention: needsPerson,
  staff: (c) => c.status === 'human',
};

export function CallList() {
  const [filter, setFilter] = useState<Filter>('all');
  const calls = useDesk((s) => s.calls);
  const playing = useDesk((s) => s.playing);
  const setPlaying = useDesk((s) => s.setPlaying);

  const visible = calls.filter(MATCHES[filter]).sort(byUrgency);
  const liveCount = calls.filter(isOnTheLine).length;
  const waiting = calls.filter(needsPerson).length;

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
              {liveCount} live · {waiting} need a person
            </p>
          </div>
        </div>
        <Button size="sm" onClick={() => setPlaying(!playing)}>
          {playing ? 'Pause scripted calls' : 'Start scripted calls'}
        </Button>
        <MatchedPairButton />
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
