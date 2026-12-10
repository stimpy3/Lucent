import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { Tag } from '@/components/ui/Tag/Tag';
import { transactionsFor } from '@/lib/account';
import type { Customer } from '@/types';

const COLUMNS = 'grid grid-cols-[4.5rem_minmax(0,1fr)_5rem_7rem] gap-3';

export function TransactionsCard({ customer }: { customer: Customer }) {
  return (
    <Card>
      <CardHeader icon="wallet" title="Recent transactions" subtitle="Last 10 days" />
      <CardBody className="gap-0">
        <div className={`${COLUMNS} pt-1 pb-2 text-2xs font-bold text-muted`}>
          <span>Date</span>
          <span>Description</span>
          <span>Account</span>
          <span className="text-right">Amount</span>
        </div>
        {transactionsFor(customer).map((t) => (
          <div
            key={`${t.date}-${t.description}`}
            className={`${COLUMNS} items-center border-t border-track py-2.5 text-body`}
          >
            <span className="text-muted">{t.date}</span>
            <span className="flex items-center gap-2 font-semibold">
              {t.description}
              {t.disputed && <Tag tone="alert">Disputed</Tag>}
            </span>
            <span className="font-mono text-xs text-muted">{t.account}</span>
            <span className="text-right font-mono font-medium">{t.amount}</span>
          </div>
        ))}
      </CardBody>
    </Card>
  );
}
