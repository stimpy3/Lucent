import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button } from '@/components/ui/Button/Button';
import { Chip } from '@/components/ui/Chip/Chip';
import { Icon } from '@/components/ui/Icon/Icon';
import { Modal } from '@/components/ui/Modal/Modal';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { borrowerOf, callerInitials, callerName, clock } from '@/lib/desk';
import { blockedActions, opener, timeline } from '@/lib/handoff-brief';
import { rupees } from '@/lib/format';
import type { Handoff } from './use-handoff';

export function HandoffModal({ handoff }: { handoff: Handoff }) {
  const { call, alsoWaiting } = handoff;
  const borrower = borrowerOf(call);
  const stretches = timeline(call).slice(-6);
  const blocked = blockedActions(call);

  return (
    <Modal className="max-w-140">
      <header className="flex items-center gap-3 bg-alert px-5 py-4">
        <Avatar size="md" tone="ink">
          <Icon name="alert" size={17} />
        </Avatar>
        <div className="flex-1 leading-tight">
          <h2 className="text-lg font-extrabold tracking-snug">A person is needed now</h2>
          <p className="text-xs font-semibold text-alert-ink">
            {call.id} · pressure is locked for the rest of this call
          </p>
        </div>
        {call.latchedAt !== null && (
          <span className="rounded-md bg-ink px-2.5 py-1.5 font-mono text-body whitespace-nowrap text-surface">
            at {clock(call.latchedAt)}
          </span>
        )}
      </header>

      <div className="flex flex-col gap-4 p-5">
        <div className="flex items-center gap-3.5">
          <Avatar size="xl" tone="accent">
            {callerInitials(call)}
          </Avatar>
          <div className="flex-1 leading-tight">
            <div className="text-title font-extrabold tracking-tight">{callerName(call)}</div>
            <div className="text-body text-muted">{call.title}</div>
          </div>
          {call.state && <StateTag state={call.state} />}
        </div>

        <p className="rounded-md bg-surface-soft px-2.5 py-2 text-body leading-snug">Why: {call.reason}.</p>

        {stretches.length > 0 && (
          <div>
            <h3 className="mb-1.5 text-xs font-bold text-muted">How the voice went</h3>
            <ol className="flex flex-wrap gap-1.5">
              {stretches.map((s) => (
                <li key={s.from} className="flex items-center gap-1.5 font-mono text-xs">
                  {clock(s.from)}
                  <StateTag state={s.state} />
                </li>
              ))}
            </ol>
          </div>
        )}

        {blocked.never.length > 0 && (
          <p className="text-body leading-snug">
            <b>Blocked:</b> {blocked.never.join(', ')}.
            {blocked.tried.map((b) => ` Ava tried to ${b.what} at ${clock(b.at)} and was stopped.`)}
          </p>
        )}

        <p className="rounded-md bg-surface-soft px-2.5 py-2 text-body leading-snug">
          <b>You could start with:</b> “{opener(call)}”
        </p>

        {borrower && (
          <div className="flex flex-wrap gap-1.5">
            <Chip tone="ink">{borrower.loan.type}</Chip>
            <Chip>Overdue {rupees(borrower.loan.overdue)}</Chip>
            <Chip>{borrower.loan.daysPastDue} days late</Chip>
            <Chip>{borrower.language}</Chip>
          </div>
        )}

        <div className="flex items-center gap-2 pt-1">
          {alsoWaiting > 0 && (
            <span className="text-xs font-bold text-warn">{alsoWaiting} more waiting after this</span>
          )}
          <span className="flex-1" />
          <Button variant="secondary" onClick={handoff.sendToBackup}>
            Send to {handoff.backupName}
          </Button>
          <Button onClick={handoff.take}>
            <Icon name="phone" size={14} />
            Take the call
          </Button>
        </div>
      </div>
    </Modal>
  );
}
