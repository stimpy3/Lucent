'use client';

import { Button } from '@/components/ui/Button/Button';
import { useApp } from '@/store/app-store';
import { useDesk } from '@/store/desk-store';
import type { DeskCall } from '@/types/desk';

export function WrapUpBar({ call }: { call: DeskCall }) {
  const handBack = useDesk((s) => s.handBack);
  const resolve = useDesk((s) => s.resolve);
  const openPromiseForm = useApp((s) => s.openPromiseForm);

  return (
    <div className="flex items-center gap-2 border-t border-line-soft bg-surface px-4 py-2.5">
      <span className="flex-1 text-xs font-bold text-muted">
        {call.latched ? 'Wrap-up · Ava cannot take this call back' : 'Wrap-up'}
      </span>
      {!call.latched && (
        <Button variant="ghost" onClick={() => handBack(call.id)}>
          Hand back to Ava
        </Button>
      )}
      {call.borrowerId && (
        <Button variant="secondary" onClick={() => openPromiseForm(call.id)}>
          Record promise
        </Button>
      )}
      <Button onClick={() => resolve(call.id)}>Resolve &amp; end call</Button>
    </div>
  );
}
