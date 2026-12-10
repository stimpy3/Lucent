import type { TagTone } from '@/components/ui/Tag/Tag';
import { TICKET_GROUPS } from '@/data/tickets';
import type { TicketGroup } from '@/types';

const TONES: Record<TicketGroup, TagTone> = {
  overdue: 'alert',
  today: 'accent',
  upcoming: 'neutral',
  waiting: 'neutral',
};

export function ticketGroup(id: TicketGroup) {
  const group = TICKET_GROUPS.find((g) => g.id === id)!;
  return { ...group, tone: TONES[id] };
}
