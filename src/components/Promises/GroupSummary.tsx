import { cn } from '@/lib/cn';
import { groupOf, PROMISE_GROUPS } from '@/lib/promises';
import type { PaymentPromise } from '@/types/promise';
import type { PromiseFilters } from './use-promise-filters';

export function GroupSummary({ promises, filters }: { promises: PaymentPromise[]; filters: PromiseFilters }) {
  return (
    <div className="grid flex-none grid-cols-5 gap-3">
      {PROMISE_GROUPS.map(({ id, label }) => {
        const active = filters.group === id;
        const idle = id === 'human' ? 'border-alert bg-alert-soft' : 'border-line bg-surface';

        return (
          <button
            key={id}
            type="button"
            onClick={() => filters.toggleGroup(id)}
            aria-pressed={active}
            className={cn(
              'flex items-center gap-3 rounded-card border px-4 py-3.5 text-left',
              active ? 'border-ink bg-ink text-surface' : idle,
            )}
          >
            <span className="text-figure-sm leading-none font-extrabold">
              {promises.filter((p) => groupOf(p) === id).length}
            </span>
            <span className="text-sm leading-tight font-bold">{label}</span>
          </button>
        );
      })}
    </div>
  );
}
