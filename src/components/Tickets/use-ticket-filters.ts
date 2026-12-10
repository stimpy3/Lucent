'use client';

import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import { TICKET_GROUPS } from '@/data/tickets';
import type { TicketGroup } from '@/types';

export type TicketsViewMode = 'table' | 'board';

/** Ticket filters and selection live in the URL, so a view can be shared or reloaded. */
export function useTicketFilters() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  const view: TicketsViewMode = params.get('view') === 'board' ? 'board' : 'table';
  const group: TicketGroup | null = TICKET_GROUPS.find((g) => g.id === params.get('group'))?.id ?? null;
  const onlyAi = params.get('ai') === '1';
  const ticketId = params.get('ticket');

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
    onlyAi,
    ticketId,
    setView: (value: TicketsViewMode) => update({ view: value === 'board' ? value : null }),
    toggleGroup: (value: TicketGroup) => update({ group: value === group ? null : value }),
    setOnlyAi: (value: boolean) => update({ ai: value ? '1' : null }),
    clearFilters: () => update({ group: null, ai: null }),
    selectTicket: (id: string | null) => update({ ticket: id }),
  };
}

export type TicketFilters = ReturnType<typeof useTicketFilters>;
