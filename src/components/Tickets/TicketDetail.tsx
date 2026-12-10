'use client';

import Link from 'next/link';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button, buttonClasses } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { Tag } from '@/components/ui/Tag/Tag';
import { CUSTOMERS } from '@/data/customers';
import { firstName } from '@/lib/format';
import { ticketGroup } from '@/lib/tickets';
import { useCallCenter } from '@/store/call-center-store';
import type { Ticket } from '@/types';

const SECTION_LABEL = 'text-2xs font-bold text-muted';

export function TicketDetail({ ticket, onClose }: { ticket: Ticket; onClose: () => void }) {
  const showToast = useCallCenter((s) => s.showToast);
  const resolveTicket = useCallCenter((s) => s.resolveTicket);
  const customer = CUSTOMERS[ticket.customerId];
  const group = ticketGroup(ticket.group);

  const fields = [
    ['Owner', ticket.owner],
    ['Promised by', ticket.by],
    ['Emotion at close', ticket.emotionAtClose],
    ['Contact', `${customer.phone} · ${customer.contact}`],
  ];

  const handleResolve = () => {
    resolveTicket(ticket.id);
    onClose();
  };

  return (
    <aside className="flex min-h-0 flex-col overflow-auto rounded-card border border-line bg-surface">
      <header className="flex flex-col gap-2.5 bg-accent px-4.5 py-4">
        <div className="flex items-center gap-2">
          <span className="flex-1 font-mono text-xs">
            {ticket.id} · {ticket.subject}
          </span>
          <button
            type="button"
            onClick={onClose}
            className="grid size-7.5 place-items-center rounded-full bg-surface"
          >
            <Icon name="x" size={14} />
          </button>
        </div>
        <div className="flex items-center gap-2.5">
          <Avatar size="lg" tone="ink">
            {customer.initials}
          </Avatar>
          <h2 className="text-title font-extrabold tracking-tight">{customer.name}</h2>
        </div>
        <div className="flex gap-1.5">
          <Tag tone={group.tone}>{group.label}</Tag>
          <Tag tone="ink">Due {ticket.due}</Tag>
        </div>
      </header>

      <div className="flex flex-col gap-4 px-4.5 py-4">
        <div className="rounded-lg border border-ink p-3.5">
          <div className={`${SECTION_LABEL} mb-1.5`}>What was promised</div>
          <p className="text-lg leading-snug font-bold tracking-snug">“{ticket.promise}”</p>
          <p className="mt-2 text-xs text-muted">
            {ticket.by} · {ticket.created} call
          </p>
        </div>

        <div className="flex flex-col gap-2">
          <div className={SECTION_LABEL}>Transcript excerpt</div>
          {ticket.context.map(([speaker, text], i) => (
            <p key={i} className="rounded-md bg-surface-soft px-2.5 py-2 text-body leading-snug">
              <span className="font-bold">{speaker}:</span> {text}
            </p>
          ))}
        </div>

        <dl>
          {fields.map(([label, value]) => (
            <div
              key={label}
              className="grid grid-cols-[7.5rem_minmax(0,1fr)] gap-2 border-t border-track py-2 text-body"
            >
              <dt className="text-muted">{label}</dt>
              <dd className="font-semibold">{value}</dd>
            </div>
          ))}
        </dl>

        <div className="flex flex-col gap-2">
          <Button onClick={() => showToast(`Dialling ${customer.name} · ${customer.phone}`)}>
            <Icon name="phone" size={14} />
            Call {firstName(customer.name)} back now
          </Button>
          <div className="flex gap-2">
            <Link
              href={`/account/${ticket.customerId}`}
              className={buttonClasses({ variant: 'secondary', className: 'flex-1' })}
            >
              View account
            </Link>
            <Button variant="secondary" className="flex-1" onClick={handleResolve}>
              Mark resolved
            </Button>
          </div>
        </div>
      </div>
    </aside>
  );
}
