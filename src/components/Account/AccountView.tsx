'use client';

import Link from 'next/link';
import { useEffect } from 'react';
import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { FieldList } from '@/components/ui/FieldList/FieldList';
import { StatTile } from '@/components/ui/StatTile/StatTile';
import { Tag } from '@/components/ui/Tag/Tag';
import { BORROWERS } from '@/data/borrowers';
import { isVulnerable } from '@/lib/borrowers';
import { cn } from '@/lib/cn';
import { isOnTheLine } from '@/lib/desk';
import { rupees } from '@/lib/format';
import { groupInfo, shortDate } from '@/lib/promises';
import { useApp } from '@/store/app-store';
import { useDesk } from '@/store/desk-store';
import { AccountHeader } from './AccountHeader';
import { ContactHistoryCard } from './ContactHistoryCard';

export function AccountView({ borrowerId }: { borrowerId: string }) {
  const borrower = BORROWERS[borrowerId];
  const calls = useDesk((s) => s.calls);
  const flagged = useDesk((s) => s.flagged);
  const promises = useApp((s) => s.promises);
  const viewBorrower = useApp((s) => s.viewBorrower);

  // The nav tab links back to whoever was viewed last.
  useEffect(() => viewBorrower(borrowerId), [borrowerId, viewBorrower]);

  const vulnerable = isVulnerable(borrower, calls, flagged);
  const liveCall = calls.find((c) => c.borrowerId === borrowerId && isOnTheLine(c));
  const own = promises.filter((p) => p.borrowerId === borrowerId);
  const { loan } = borrower;

  return (
    <div className="h-full overflow-auto">
      <div className="mx-auto grid max-w-350 grid-cols-12 gap-3 pb-6">
        <nav className="col-span-12 flex flex-wrap gap-1.5">
          {Object.values(BORROWERS).map((b) => (
            <Link
              key={b.id}
              href={`/account/${b.id}`}
              className={cn(
                'rounded-control border px-3 py-1.5 text-xs font-bold',
                b.id === borrowerId ? 'border-ink bg-ink text-surface' : 'border-line bg-surface',
              )}
            >
              {b.name}
            </Link>
          ))}
        </nav>

        <div className="col-span-12">
          <AccountHeader borrower={borrower} vulnerable={vulnerable} liveCallId={liveCall?.id} />
        </div>

        <div className="col-span-12 grid grid-cols-3 gap-3">
          <StatTile highlight icon="wallet" label="Overdue" value={rupees(loan.overdue)} detail={loan.type} />
          <StatTile icon="clock" label="Days past due" value={loan.daysPastDue} detail="as of 10 Dec" />
          <StatTile icon="file" label="Monthly instalment" value={rupees(loan.emi)} detail="EMI" />
        </div>

        <div className="col-span-8 flex flex-col gap-3">
          <ContactHistoryCard borrower={borrower} calls={calls} />
          <Card>
            <CardHeader icon="inbox" title="Promises to pay" subtitle="Credibility: not attempted" />
            <CardBody className="gap-2">
              {own.map((promise) => (
                <Link
                  key={promise.id}
                  href={`/tickets?promise=${promise.id}`}
                  className="flex items-center gap-3 rounded-lg border border-line px-3 py-2.5 hover:border-ink"
                >
                  <span className="font-mono text-2xs text-muted">{promise.id}</span>
                  <span className="flex-1 text-body font-semibold">
                    {rupees(promise.amount)} by {shortDate(promise.due)}
                  </span>
                  <Tag tone={groupInfo(promise).tone}>{promise.status}</Tag>
                </Link>
              ))}
              {own.length === 0 && <p className="text-body text-muted">No promises recorded.</p>}
            </CardBody>
          </Card>
        </div>

        <div className="col-span-4 flex flex-col gap-3">
          <Card tone="soft">
            <CardHeader icon="spark" title="Restructuring options" />
            <CardBody className="gap-1.5">
              {borrower.options.map((option) => (
                <p key={option} className="rounded-lg border border-line bg-surface px-3 py-2 text-body">
                  {option}
                </p>
              ))}
            </CardBody>
          </Card>
          <Card>
            <CardHeader icon="user" title="Profile" />
            <CardBody>
              <FieldList
                fields={[
                  ['Language', borrower.language],
                  ['City', borrower.city],
                  ['Consent', borrower.consent ? 'Given for voice analysis' : 'Not given'],
                  ['Vulnerable', vulnerable ? 'Yes: no pressure' : 'Not recorded'],
                ]}
              />
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  );
}
