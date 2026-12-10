'use client';

import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { isOnTheLine } from '@/lib/desk';
import { STATES } from '@/lib/states';
import { useDesk } from '@/store/desk-store';
import type { State } from '@/types/desk';

export function CallsByStateCard() {
  const calls = useDesk((s) => s.calls);
  const live = calls.filter(isOnTheLine);

  return (
    <Card>
      <CardHeader icon="chart" title="Calls by state" subtitle="Latest state heard on each live call" />
      <CardBody>
        <div className="grid grid-cols-5 gap-2.5">
          {(Object.keys(STATES) as State[]).map((state) => (
            <div key={state} className="flex flex-col items-start gap-2.5 rounded-lg border border-line p-3">
              <span className="text-figure-sm leading-none font-extrabold tracking-tighter">
                {live.filter((c) => c.state === state).length}
              </span>
              <StateTag state={state} />
            </div>
          ))}
        </div>
      </CardBody>
    </Card>
  );
}
