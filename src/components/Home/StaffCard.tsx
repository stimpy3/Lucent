'use client';

import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { Tag } from '@/components/ui/Tag/Tag';
import { CURRENT_AGENT } from '@/config';
import { SPECIALISTS } from '@/data/team';
import { isMine } from '@/lib/calls';
import { useCallCenter } from '@/store/call-center-store';

export function StaffCard() {
  const onCall = useCallCenter((s) => s.calls.some(isMine));

  return (
    <Card>
      <CardHeader icon="users" title="Specialists on shift" subtitle="Handoff routing" />
      <CardBody>
        {SPECIALISTS.map((person) => {
          const me = person.name === CURRENT_AGENT.name;
          const status = me && onCall ? 'On call' : person.status;
          return (
            <div key={person.initials} className="flex items-center gap-2.5">
              <div className="grid size-7.5 place-items-center rounded-lg border border-ink text-2xs font-extrabold">
                {person.initials}
              </div>
              <div className="min-w-0 flex-1 leading-tight">
                <div className="text-body font-bold">
                  {person.name}
                  {me && ' (you)'}
                </div>
                <div className="text-xs text-muted">{person.desk}</div>
              </div>
              <Tag tone={status === 'Available' ? 'accent' : 'neutral'} dot>
                {status}
              </Tag>
            </div>
          );
        })}
      </CardBody>
    </Card>
  );
}
