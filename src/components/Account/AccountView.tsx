'use client';

import { useEffect } from 'react';
import { ApplicationList } from '@/components/CustomerRecords/ApplicationList';
import { IssueList } from '@/components/CustomerRecords/IssueList';
import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { CUSTOMERS } from '@/data/customers';
import { isLive } from '@/lib/calls';
import { useCallCenter } from '@/store/call-center-store';
import type { CustomerId } from '@/types';
import { AccountHeader } from './AccountHeader';
import { BalanceTiles } from './BalanceTiles';
import { ContactHistoryCard } from './ContactHistoryCard';
import { FollowUpsCard } from './FollowUpsCard';
import { ProfileCard } from './ProfileCard';
import { TransactionsCard } from './TransactionsCard';

export function AccountView({ customerId }: { customerId: CustomerId }) {
  const customer = CUSTOMERS[customerId];
  const liveCall = useCallCenter((s) => s.calls.find((c) => c.customerId === customerId && isLive(c)));
  const viewCustomer = useCallCenter((s) => s.viewCustomer);

  // The nav tab links back to whoever was viewed last.
  useEffect(() => viewCustomer(customerId), [customerId, viewCustomer]);

  return (
    <div className="h-full overflow-auto">
      <div className="mx-auto grid max-w-350 grid-cols-12 gap-3 pb-6">
        <div className="col-span-12">
          <AccountHeader customer={customer} liveCallId={liveCall?.id} />
        </div>
        <div className="col-span-12">
          <BalanceTiles accounts={customer.accounts} />
        </div>

        <div className="col-span-8 flex flex-col gap-3">
          <TransactionsCard customer={customer} />
          <ContactHistoryCard customer={customer} liveCall={liveCall} />
        </div>

        <div className="col-span-4 flex flex-col gap-3">
          <FollowUpsCard customerId={customerId} />
          <Card>
            <CardHeader icon="file" title="Applications" />
            <CardBody className="gap-0">
              <ApplicationList applications={customer.applications} />
            </CardBody>
          </Card>
          <Card>
            <CardHeader icon="alert" title="Cases & issues" />
            <CardBody className="gap-0">
              <IssueList issues={customer.issues} />
            </CardBody>
          </Card>
          <ProfileCard customer={customer} />
        </div>
      </div>
    </div>
  );
}
