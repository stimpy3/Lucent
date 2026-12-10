'use client';

import Link from 'next/link';
import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { Tag } from '@/components/ui/Tag/Tag';
import { ticketGroup } from '@/lib/tickets';
import { useCallCenter } from '@/store/call-center-store';
import type { CustomerId } from '@/types';

export function FollowUpsCard({ customerId }: { customerId: CustomerId }) {
  const tickets = useCallCenter((s) => s.tickets);
  const open = tickets.filter((t) => t.customerId === customerId);

  return (
    <Card tone="soft">
      <CardHeader icon="inbox" title="Open follow-ups" subtitle="Promises still outstanding" />
      <CardBody className="gap-2">
        {open.map((ticket) => {
          const group = ticketGroup(ticket.group);
          return (
            <Link
              key={ticket.id}
              href={`/tickets?ticket=${ticket.id}`}
              className="flex flex-col gap-1.5 rounded-lg border border-line bg-surface px-3 py-2.5 hover:border-ink"
            >
              <div className="flex items-center gap-2 text-2xs whitespace-nowrap text-muted">
                <span className="font-mono">{ticket.id}</span>
                <span>Due {ticket.due}</span>
                <span className="ml-auto">
                  <Tag tone={group.tone}>{group.label}</Tag>
                </span>
              </div>
              <span className="text-body font-semibold">“{ticket.promise}”</span>
            </Link>
          );
        })}
        {open.length === 0 && <p className="text-body text-muted">Nothing promised and outstanding.</p>}
      </CardBody>
    </Card>
  );
}
