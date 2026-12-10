'use client';

import Link from 'next/link';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button, buttonClasses } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { cn } from '@/lib/cn';
import { useCallCenter } from '@/store/call-center-store';
import type { Customer } from '@/types';

const CHIP = 'rounded-sm border px-2 py-1 text-2xs font-bold whitespace-nowrap';

interface AccountHeaderProps {
  customer: Customer;
  /** Set when this customer is on a call right now. */
  liveCallId?: string;
}

export function AccountHeader({ customer, liveCallId }: AccountHeaderProps) {
  const showToast = useCallCenter((s) => s.showToast);
  const selectCall = useCallCenter((s) => s.selectCall);

  return (
    <div className="flex items-center gap-4.5 rounded-card bg-ink px-5 py-4.5 text-surface">
      <Link
        href="/console"
        className="grid size-9.5 flex-none place-items-center rounded-full border border-ink-line hover:bg-ink-raised"
      >
        <Icon name="back" />
      </Link>
      <Avatar size="2xl" tone="accent">
        {customer.initials}
      </Avatar>
      <div className="min-w-0 flex-1">
        <div className="font-mono text-xs text-muted-inverse">
          {customer.reference} · Customer since {customer.since}
        </div>
        <h1 className="text-3xl leading-tight font-extrabold tracking-tighter">{customer.name}</h1>
        <div className="mt-1.5 flex flex-wrap gap-1.5">
          <span className={cn(CHIP, 'border-accent bg-accent text-ink')}>{customer.segment}</span>
          <span className={cn(CHIP, 'border-ink-line')}>{customer.contact}</span>
          <span className={cn(CHIP, 'border-ink-line')}>{customer.city}</span>
        </div>
      </div>

      {liveCallId && (
        <Link
          href="/console"
          onClick={() => selectCall(liveCallId)}
          className={buttonClasses({ variant: 'alert' })}
        >
          <span className="size-1.75 rounded-full bg-ink" />
          On a live call
        </Link>
      )}
      <Button variant="inverseOutline" onClick={() => showToast(`New case started for ${customer.name}`)}>
        New case
      </Button>
      <Button variant="inverse" onClick={() => showToast(`Dialling ${customer.phone}…`)}>
        <Icon name="phone" size={14} />
        Call customer
      </Button>
    </div>
  );
}
