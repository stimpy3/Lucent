'use client';

import { StatTile } from '@/components/ui/StatTile/StatTile';
import { isOnTheLine, needsPerson } from '@/lib/desk';
import { groupOf, isOutstanding } from '@/lib/promises';
import { useApp } from '@/store/app-store';
import { useDesk } from '@/store/desk-store';

export function KpiGrid() {
  const calls = useDesk((s) => s.calls);
  const promises = useApp((s) => s.promises);
  const due = promises.filter((p) => ['overdue', 'today'].includes(groupOf(p))).length;

  return (
    <div className="grid grid-cols-2 gap-3">
      <StatTile
        highlight
        icon="phone"
        label="Live calls"
        value={calls.filter(isOnTheLine).length}
        detail={`${calls.filter(needsPerson).length} waiting for a person`}
      />
      <StatTile
        icon="alert"
        label="Locked to a person"
        value={calls.filter((c) => c.latched).length}
        detail="calls today"
      />
      <StatTile icon="clock" label="Promises due" value={due} detail="today or overdue" />
      <StatTile
        icon="inbox"
        label="Open promises"
        value={promises.filter(isOutstanding).length}
        detail={`${promises.filter((p) => p.status === 'needs human').length} need a person`}
      />
    </div>
  );
}
