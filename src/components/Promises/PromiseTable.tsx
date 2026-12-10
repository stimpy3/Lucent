import { Avatar } from '@/components/ui/Avatar/Avatar';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { BORROWERS } from '@/data/borrowers';
import { cn } from '@/lib/cn';
import { rupees } from '@/lib/format';
import { groupInfo, shortDate } from '@/lib/promises';
import type { PaymentPromise } from '@/types/promise';

const COLUMNS = 'grid grid-cols-[4.5rem_minmax(0,1.2fr)_5.5rem_4rem_minmax(0,1fr)_7rem] gap-3.5';

export interface PromiseListProps {
  promises: PaymentPromise[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function PromiseTable({ promises, selectedId, onSelect }: PromiseListProps) {
  return (
    <div className="rounded-card border border-line bg-surface p-1.5">
      <div className={cn(COLUMNS, 'px-2.5 py-2 text-2xs font-bold text-muted')}>
        <span>Promise</span>
        <span>Borrower</span>
        <span>Amount</span>
        <span>Due</span>
        <span>State when said</span>
        <span>Status</span>
      </div>
      {promises.map((promise) => {
        const borrower = BORROWERS[promise.borrowerId];
        const group = groupInfo(promise);

        return (
          <button
            key={promise.id}
            type="button"
            onClick={() => onSelect(promise.id)}
            className={cn(
              COLUMNS,
              'w-full items-center rounded-lg p-2.5 text-left outline-ink hover:outline-1',
              promise.id === selectedId && 'bg-surface-sunken outline-1',
            )}
          >
            <span className="font-mono text-xs">{promise.id}</span>
            <span className="flex min-w-0 items-center gap-2.5">
              <Avatar>{borrower.initials}</Avatar>
              <span className="truncate text-body font-bold">{borrower.name}</span>
            </span>
            <span className="font-mono text-xs">{rupees(promise.amount)}</span>
            <span className="font-mono text-xs">{shortDate(promise.due)}</span>
            <span>{promise.state && <StateTag state={promise.state} />}</span>
            <span>
              <Tag tone={group.tone}>{promise.status}</Tag>
            </span>
          </button>
        );
      })}
    </div>
  );
}
