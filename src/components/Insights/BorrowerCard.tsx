import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { Chip } from '@/components/ui/Chip/Chip';
import type { Borrower } from '@/data/borrowers';
import { rupees } from '@/lib/format';

/** The borrower's loan beside a call. */
export function BorrowerCard({ borrower }: { borrower: Borrower }) {
  const { loan } = borrower;

  return (
    <Card tone="accent">
      <CardHeader icon="user" title={borrower.name} subtitle={`${borrower.city} · ${borrower.language}`} />
      <CardBody>
        <div className="flex flex-wrap gap-1.5">
          <Chip tone="ink">{loan.type}</Chip>
          <Chip>EMI {rupees(loan.emi)}</Chip>
          <Chip>Overdue {rupees(loan.overdue)}</Chip>
          <Chip>{loan.daysPastDue} days late</Chip>
        </div>
      </CardBody>
    </Card>
  );
}
