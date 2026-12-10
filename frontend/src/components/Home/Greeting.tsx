'use client';

import Link from 'next/link';
import { buttonClasses } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { AI_AGENT_NAME, CURRENT_AGENT } from '@/config';
import { isOnTheLine, needsPerson } from '@/lib/desk';
import { useDesk } from '@/store/desk-store';

export function Greeting() {
  const aiCount = useDesk((s) => s.calls.filter((c) => c.status === 'ai' && isOnTheLine(c)).length);
  const pendingCount = useDesk((s) => s.calls.filter(needsPerson).length);

  return (
    <div className="flex h-full min-h-50 gap-5 rounded-card bg-accent px-6 py-5.5">
      <div className="flex flex-1 flex-col gap-2">
        <span className="text-xs font-bold text-accent-ink">Thursday 10 December · Afternoon shift</span>
        <h1 className="text-figure leading-none font-extrabold tracking-tighter">
          Good afternoon, {CURRENT_AGENT.firstName}
        </h1>
        <p className="max-w-95 text-sm text-accent-ink-deep">
          {AI_AGENT_NAME} is on {aiCount} {aiCount === 1 ? 'call' : 'calls'}.{' '}
          {pendingCount
            ? `${pendingCount} waiting for a person right now.`
            : 'No calls are waiting for a person right now.'}
        </p>
        <div className="mt-auto flex gap-2">
          <Link href="/console" className={buttonClasses()}>
            Open live console
            <Icon name="arrow" size={14} />
          </Link>
          <Link href="/tickets" className={buttonClasses({ variant: 'plain' })}>
            Promises to pay
          </Link>
        </div>
      </div>
    </div>
  );
}
