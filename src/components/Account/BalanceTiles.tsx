import { Icon } from '@/components/ui/Icon/Icon';
import { cn } from '@/lib/cn';
import type { Account } from '@/types';

export function BalanceTiles({ accounts }: { accounts: Account[] }) {
  return (
    <div className="grid grid-cols-[repeat(auto-fit,minmax(14rem,1fr))] gap-3">
      {accounts.map((account) => (
        <div
          key={account.number}
          className="flex flex-col gap-1.5 rounded-card border border-line bg-surface px-4 py-3.5"
        >
          <div className="flex items-center gap-2">
            <span className="grid size-6.5 place-items-center rounded-md bg-accent-soft">
              <Icon name="wallet" size={13} />
            </span>
            <span className="flex-1 text-body font-bold">{account.name}</span>
            <span className="font-mono text-2xs text-muted">{account.number}</span>
          </div>
          <span className="text-figure-sm leading-none font-extrabold tracking-tighter">
            {account.balance}
          </span>
          <span className={cn('text-xs', account.warn ? 'font-bold text-warn' : 'font-medium text-muted')}>
            {account.note}
          </span>
        </div>
      ))}
    </div>
  );
}
