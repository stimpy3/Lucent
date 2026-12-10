'use client';

import Link from 'next/link';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button, buttonClasses } from '@/components/ui/Button/Button';
import { Chip } from '@/components/ui/Chip/Chip';
import { Icon } from '@/components/ui/Icon/Icon';
import type { Borrower } from '@/data/borrowers';
import { useApp } from '@/store/app-store';
import { useDesk } from '@/store/desk-store';

interface AccountHeaderProps {
  borrower: Borrower;
  vulnerable: boolean;
  /** Set when this borrower is on a call right now. */
  liveCallId?: string;
}

export function AccountHeader({ borrower, vulnerable, liveCallId }: AccountHeaderProps) {
  const showToast = useApp((s) => s.showToast);
  const select = useDesk((s) => s.select);

  return (
    <div className="flex items-center gap-4.5 rounded-card bg-ink px-5 py-4.5 text-surface">
      <Avatar size="2xl" tone="accent">
        {borrower.initials}
      </Avatar>
      <div className="min-w-0 flex-1">
        <h1 className="text-3xl leading-tight font-extrabold tracking-tighter">{borrower.name}</h1>
        <p className="text-xs text-muted-inverse">
          {borrower.city} · {borrower.language}
        </p>
        <div className="mt-1.5 flex flex-wrap gap-1.5 text-ink">
          <Chip>
            {borrower.consent ? 'Voice analysed for state, with consent' : 'No voice analysis consent'}
          </Chip>
          {vulnerable && <Chip tone="alert">Vulnerable · no pressure</Chip>}
        </div>
      </div>

      {liveCallId && (
        <Link
          href="/console"
          onClick={() => select(liveCallId)}
          className={buttonClasses({ variant: 'alert' })}
        >
          On a call now
        </Link>
      )}
      {!vulnerable && (
        <Button
          variant="inverseOutline"
          onClick={() => showToast(`Payment reminder noted for ${borrower.name}`)}
        >
          Send payment reminder
        </Button>
      )}
      <Button
        variant="inverse"
        onClick={() =>
          showToast(
            vulnerable ? `Support call to ${borrower.name}: no payment ask` : `Calling ${borrower.name}`,
          )
        }
      >
        <Icon name="phone" size={14} />
        {vulnerable ? 'Call to offer support' : 'Call borrower'}
      </Button>
    </div>
  );
}
