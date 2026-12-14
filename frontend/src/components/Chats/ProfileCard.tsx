import { Card } from '@/components/ui/Card/Card';
import { Facts } from '@/components/ui/Facts/Facts';
import { Tag } from '@/components/ui/Tag/Tag';
import { type Borrower, rupees, TRAITS } from '@/lib/borrowers';

/** Who is being called. */
export function ProfileCard({ borrower: b }: { borrower: Borrower }) {
  return (
    <Card icon="user" title={b.name} subtitle={`${b.age} · ${b.city}`}>
      {b.traits.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {b.traits.map((trait) => (
            <Tag key={trait} tone={trait === 'vulnerable' ? 'alert' : 'accent'}>
              {TRAITS[trait]}
            </Tag>
          ))}
        </div>
      )}
      <Facts
        facts={[
          ['Loan', `${b.loan_type}, EMI ${rupees(b.emi)}`],
          ['Overdue', `${rupees(b.overdue)}, ${b.days_late} days`],
        ]}
      />
      {b.changes?.length > 0 && (
        <div className="text-xs">
          <p className="font-semibold">What this changes</p>
          <ul className="list-disc pl-4">
            {b.changes.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </div>
      )}
      <details className="text-xs">
        <summary className="cursor-pointer font-semibold">
          Earlier contacts{b.broken_promises > 0 && ` · ${b.broken_promises} broken promises`}
        </summary>
        <ul className="mt-1 flex flex-col gap-1">
          {b.history.map(({ date, summary }) => (
            <li key={date}>
              <span className="font-mono text-muted">{date}</span> {summary}
            </li>
          ))}
        </ul>
      </details>
    </Card>
  );
}
