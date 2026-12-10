import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { Meter } from '@/components/ui/Meter/Meter';
import { historyFor } from '@/lib/account';
import type { Call, Customer } from '@/types';

interface ContactHistoryCardProps {
  customer: Customer;
  liveCall?: Call;
}

export function ContactHistoryCard({ customer, liveCall }: ContactHistoryCardProps) {
  return (
    <Card>
      <CardHeader icon="message" title="Contact history" subtitle="Peak emotion per contact" />
      <CardBody className="gap-0">
        {historyFor(customer, liveCall).map((entry) => (
          <div
            key={entry.date}
            className="grid grid-cols-[7rem_minmax(0,1fr)_11rem] items-center gap-4 border-t border-track py-3"
          >
            <div className="font-mono text-2xs leading-snug text-muted">{entry.date}</div>
            <div className="min-w-0 leading-snug">
              <div className="text-2xs font-bold text-accent-text">{entry.channel}</div>
              <div className="text-body">{entry.summary}</div>
            </div>
            <div className="flex flex-col gap-1.25">
              <span className="text-xs font-semibold">{entry.peak}</span>
              <Meter value={entry.peakLevel} showValue={false} />
            </div>
          </div>
        ))}
      </CardBody>
    </Card>
  );
}
