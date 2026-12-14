'use client';

import { useEffect, useRef } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import type { State } from '@/types/desk';

export const BACKUP = 'Rosa Lindqvist';

interface Props {
  reason: string;
  /** On the chat's clock. */
  at: string;
  borrower: string;
  overdue?: number;
  /** The last state heard, if anyone spoke. */
  state?: State;
  /** Undefined while it is being saved, null if it was not. */
  ticket?: { number: number } | null;
  onTake: () => void;
  onSend: () => void;
}

/** Closes only by one of its two buttons: whoever builds this stops rendering it. */
export function HandoffPopup({ reason, at, borrower, overdue, state, ticket, onTake, onSend }: Props) {
  const dialog = useRef<HTMLDialogElement | null>(null);
  const open = () => {
    const d = dialog.current;
    if (!d || d.open) return;
    d.showModal();
    d.querySelector<HTMLElement>('[data-autofocus]')?.focus();
  };
  useEffect(open, []);

  return (
    <dialog
      ref={dialog}
      aria-labelledby="handoff-title"
      onCancel={(e) => e.preventDefault()}
      onKeyDown={(e) => e.key === 'Escape' && e.preventDefault()}
      // A browser may close it anyway on a second Escape.
      onClose={open}
      className="enter m-auto w-[min(32rem,calc(100vw-2.5rem))] overflow-hidden rounded-card bg-surface p-0 text-ink backdrop:bg-ink/55"
    >
      <header className="flex items-center gap-3 bg-alert px-5 py-4">
        <div className="mr-auto leading-tight">
          <h2 id="handoff-title" className="text-lg font-extrabold tracking-snug">
            A person is needed now
          </h2>
          <p className="text-xs font-semibold text-alert-ink">
            Ava will not speak to them again on this call
          </p>
        </div>
        <span className="rounded-control bg-ink px-2.5 py-1.5 font-mono text-body whitespace-nowrap text-surface">
          at {at}
        </span>
      </header>
      <div className="flex flex-col gap-3 p-5">
        <div className="flex items-center gap-3">
          <div className="mr-auto leading-tight">
            <p className="text-title font-extrabold tracking-tight">{borrower}</p>
            {overdue !== undefined && (
              <p className="text-body text-muted">Overdue ₹{overdue.toLocaleString('en-IN')}</p>
            )}
          </div>
          {state && <StateTag state={state} />}
        </div>
        <p className="rounded-control bg-surface-soft px-2.5 py-2 text-body">Why: {reason}</p>
        <p className="text-xs text-muted">
          {ticket === undefined
            ? 'Saving the ticket…'
            : ticket
              ? `Ticket #${ticket.number}`
              : 'No ticket was saved.'}
        </p>
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={onSend}>
            Send to {BACKUP}
          </Button>
          <Button data-autofocus onClick={onTake}>
            Take the call
          </Button>
        </div>
      </div>
    </dialog>
  );
}
