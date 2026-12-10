import { StateTag } from '@/components/ui/StateTag/StateTag';
import { BORROWERS } from '@/data/borrowers';
import { cn } from '@/lib/cn';
import { rupees } from '@/lib/format';
import { groupOf, PROMISE_GROUPS, shortDate } from '@/lib/promises';
import type { PromiseListProps } from './PromiseTable';

export function PromiseBoard({ promises, selectedId, onSelect }: PromiseListProps) {
  return (
    <div className="grid grid-cols-[repeat(5,minmax(11rem,1fr))] items-start gap-3">
      {PROMISE_GROUPS.map(({ id, label }) => {
        const column = promises.filter((p) => groupOf(p) === id);
        return (
          <div
            key={id}
            className="flex flex-col gap-2 rounded-card border border-line-soft bg-surface-soft p-2.5"
          >
            <div className="flex items-center gap-2 px-1">
              <h2 className="flex-1 text-body font-bold">{label}</h2>
              <span className="font-mono text-xs text-muted">{column.length}</span>
            </div>

            {column.map((promise) => (
              <button
                key={promise.id}
                type="button"
                onClick={() => onSelect(promise.id)}
                className={cn(
                  'flex flex-col items-start gap-2 rounded-lg border bg-surface p-3 text-left hover:border-ink',
                  promise.id === selectedId ? 'border-ink' : 'border-line',
                )}
              >
                <span className="font-mono text-2xs text-muted">
                  {promise.id} · due {shortDate(promise.due)}
                </span>
                <span className="text-sm font-bold">{BORROWERS[promise.borrowerId].name}</span>
                <span className="font-mono text-xs">{rupees(promise.amount)}</span>
                {promise.state && <StateTag state={promise.state} />}
              </button>
            ))}
          </div>
        );
      })}
    </div>
  );
}
