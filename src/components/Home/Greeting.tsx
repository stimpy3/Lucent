'use client';

import Link from 'next/link';
import { buttonClasses } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { CURRENT_AGENT } from '@/config';
import { isHandledByAi } from '@/lib/calls';
import { useCallCenter } from '@/store/call-center-store';

export function Greeting() {
  const aiCount = useCallCenter((s) => s.calls.filter(isHandledByAi).length);
  const pendingCount = useCallCenter((s) => s.calls.filter((c) => c.status === 'pending').length);

  return (
    <div className="flex h-full min-h-50 gap-5 rounded-card bg-accent px-6 py-5.5">
      <div className="flex flex-1 flex-col gap-2">
        <span className="text-xs font-bold text-accent-ink">Thursday 10 December · Afternoon shift</span>
        <h1 className="text-figure leading-none font-extrabold tracking-tighter">
          Good afternoon, {CURRENT_AGENT.firstName}
        </h1>
        <p className="max-w-95 text-sm text-accent-ink-deep">
          Ava is on {aiCount} calls.{' '}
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
            Open tickets
          </Link>
        </div>
      </div>

      <div className="grid w-37.5 place-items-center">
        <div className="grid size-30 place-content-center rounded-full border-2 border-ink bg-surface text-center leading-none">
          <div className="text-figure-lg font-extrabold tracking-tighter">{pendingCount}</div>
          <div className="mt-1 text-2xs font-bold text-muted">need a person</div>
        </div>
      </div>
    </div>
  );
}
