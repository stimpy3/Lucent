'use client';

import Link from 'next/link';
import { Button, buttonClasses } from '@/components/ui/Button/Button';
import { FieldList } from '@/components/ui/FieldList/FieldList';
import { Icon } from '@/components/ui/Icon/Icon';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { BORROWERS } from '@/data/borrowers';
import { clock } from '@/lib/desk';
import { rupees } from '@/lib/format';
import { CREDIBILITY_VERDICT, groupInfo, isOutstanding, shortDate } from '@/lib/promises';
import { useApp } from '@/store/app-store';
import type { PaymentPromise } from '@/types/promise';

export function PromiseDetail({ promise, onClose }: { promise: PaymentPromise; onClose: () => void }) {
  const closePromise = useApp((s) => s.closePromise);
  const borrower = BORROWERS[promise.borrowerId];

  return (
    <aside className="flex min-h-0 flex-col overflow-auto rounded-card border border-line bg-surface">
      <header className="flex flex-col gap-2 bg-accent px-4.5 py-4">
        <div className="flex items-center gap-2">
          <span className="flex-1 font-mono text-xs">{promise.id}</span>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="grid size-7.5 place-items-center rounded-full bg-surface"
          >
            <Icon name="x" size={14} />
          </button>
        </div>
        <h2 className="text-title font-extrabold tracking-tight">{borrower.name}</h2>
        <div className="flex gap-1.5">
          <Tag tone={groupInfo(promise).tone}>{promise.status}</Tag>
          <Tag tone="ink">
            {rupees(promise.amount)} by {shortDate(promise.due)}
          </Tag>
        </div>
      </header>

      <div className="flex flex-col gap-4 px-4.5 py-4">
        <p className="rounded-lg border border-ink p-3.5 text-lg leading-snug font-bold">“{promise.words}”</p>

        {promise.excerpt.length > 0 && (
          <div className="flex flex-col gap-2">
            <div className="text-2xs font-bold text-muted">Transcript excerpt</div>
            {promise.excerpt.map(([speaker, text], i) => (
              <p key={i} className="rounded-md bg-surface-soft px-2.5 py-2 text-body leading-snug">
                <span className="font-bold">{speaker}:</span> {text}
              </p>
            ))}
          </div>
        )}

        <FieldList
          fields={[
            ['State when said', promise.state ? <StateTag state={promise.state} /> : 'Not heard'],
            ['Credibility', CREDIBILITY_VERDICT],
            ['Recorded by', promise.recordedBy],
            [
              'Call',
              promise.second === null ? promise.callId : `${promise.callId} at ${clock(promise.second)}`,
            ],
          ]}
        />

        {isOutstanding(promise) && (
          <div className="flex gap-2">
            <Button className="flex-1" onClick={() => closePromise(promise.id, 'kept')}>
              Mark kept
            </Button>
            <Button variant="secondary" className="flex-1" onClick={() => closePromise(promise.id, 'broken')}>
              Mark broken
            </Button>
          </div>
        )}
        <Link href={`/account/${promise.borrowerId}`} className={buttonClasses({ variant: 'outline' })}>
          View borrower
        </Link>
      </div>
    </aside>
  );
}
