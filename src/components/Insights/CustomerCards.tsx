import { ApplicationList } from '@/components/CustomerRecords/ApplicationList';
import { IssueList } from '@/components/CustomerRecords/IssueList';
import { Card, CardAction, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { CUSTOMERS } from '@/data/customers';
import { cn } from '@/lib/cn';
import type { CustomerId } from '@/types';

const CHIP = 'rounded-sm px-2 py-1 text-2xs font-bold whitespace-nowrap';

/** The caller's records beside a live call. */
export function CustomerCards({ customerId }: { customerId: CustomerId }) {
  const customer = CUSTOMERS[customerId];

  return (
    <>
      <Card tone="accent">
        <CardHeader
          icon="user"
          title={customer.name}
          subtitle={`${customer.reference} · since ${customer.since}`}
        >
          <CardAction href={`/account/${customerId}`}>Full account</CardAction>
        </CardHeader>
        <CardBody>
          <div className="flex flex-wrap gap-1.5">
            <span className={cn(CHIP, 'bg-ink text-surface')}>{customer.segment}</span>
            <span className={cn(CHIP, 'bg-surface')}>{customer.contact}</span>
            <span className={cn(CHIP, 'bg-surface')}>{customer.city}</span>
          </div>
        </CardBody>
      </Card>

      <Card>
        <CardHeader icon="wallet" title="Accounts" />
        <CardBody className="gap-0">
          {customer.accounts.map((account) => (
            <div key={account.number} className="flex items-center gap-2.5 border-t border-track py-2.25">
              <div className="min-w-0 flex-1 leading-snug">
                <div className="text-body font-semibold">
                  {account.name}{' '}
                  <span className="font-mono text-2xs font-medium text-muted">{account.number}</span>
                </div>
                <div
                  className={cn('text-xs', account.warn ? 'font-bold text-warn' : 'font-medium text-muted')}
                >
                  {account.note}
                </div>
              </div>
              <span className="font-mono text-body font-medium">{account.balance}</span>
            </div>
          ))}
        </CardBody>
      </Card>

      <Card>
        <CardHeader icon="file" title="Recent applications" />
        <CardBody className="gap-0">
          <ApplicationList applications={customer.applications} />
        </CardBody>
      </Card>

      <Card>
        <CardHeader icon="alert" title="Issues raised" />
        <CardBody className="gap-0">
          <IssueList issues={customer.issues} />
        </CardBody>
      </Card>
    </>
  );
}
