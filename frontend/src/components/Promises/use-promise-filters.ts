'use client';

import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import { PROMISE_GROUPS, type PromiseGroup } from '@/lib/promises';

export type PromisesViewMode = 'table' | 'board';

/** Filters and selection live in the URL, so a view can be shared or reloaded. */
export function usePromiseFilters() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  const view: PromisesViewMode = params.get('view') === 'board' ? 'board' : 'table';
  const group: PromiseGroup | null = PROMISE_GROUPS.find((g) => g.id === params.get('group'))?.id ?? null;
  const promiseId = params.get('promise');

  /** Merges changes into the URL; null removes a parameter. */
  const update = (changes: Record<string, string | null>) => {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(changes)) {
      if (value === null) next.delete(key);
      else next.set(key, value);
    }
    const query = next.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
  };

  return {
    view,
    group,
    promiseId,
    setView: (value: PromisesViewMode) => update({ view: value === 'board' ? value : null }),
    toggleGroup: (value: PromiseGroup) => update({ group: value === group ? null : value }),
    clearFilters: () => update({ group: null }),
    select: (id: string | null) => update({ promise: id }),
  };
}

export type PromiseFilters = ReturnType<typeof usePromiseFilters>;
