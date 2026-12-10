import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { Meter } from '@/components/ui/Meter/Meter';
import { Modal } from '@/components/ui/Modal/Modal';
import { EMOTIONS } from '@/lib/emotions';
import { formatDuration } from '@/lib/format';
import type { Handoff } from './use-handoff';

export function HandoffModal({ handoff }: { handoff: Handoff }) {
  const { call, customer, reasons } = handoff;

  return (
    <Modal className="max-w-160">
      <header className="flex items-center gap-3 bg-alert px-5 py-4">
        <Avatar size="md" tone="ink">
          <Icon name="alert" size={17} />
        </Avatar>
        <div className="flex-1 leading-tight">
          <h2 className="text-lg font-extrabold tracking-snug">Handoff detected</h2>
          <p className="text-xs font-semibold text-alert-ink">
            {call.id} · routed to you, {handoff.queue}
          </p>
        </div>
        <span className="rounded-md bg-ink px-2.5 py-1.5 font-mono text-body whitespace-nowrap text-surface">
          On hold {handoff.waiting}
        </span>
      </header>

      <div className="flex flex-col gap-4 p-5">
        <div className="flex items-center gap-3.5">
          <Avatar size="xl" tone="accent">
            {customer.initials}
          </Avatar>
          <div className="flex-1 leading-tight">
            <div className="text-title font-extrabold tracking-tight">{customer.name}</div>
            <div className="text-body text-muted">
              {call.topic} · {formatDuration(call.durationSeconds)} with Ava
            </div>
          </div>
          <div className="grid size-18 place-content-center rounded-full border-2 border-alert text-center leading-none">
            <div className="text-title font-extrabold">{call.escalation.toFixed(2)}</div>
            <div className="mt-0.5 text-2xs font-bold text-muted">INDEX</div>
          </div>
        </div>

        <ul className="flex flex-col gap-1.5">
          {reasons.map((reason) => (
            <li
              key={reason}
              className="flex items-start gap-2.5 rounded-md bg-surface-soft px-2.5 py-2 text-body leading-snug"
            >
              <Icon name="arrow" size={14} className="mt-0.5" />
              <span>{reason}</span>
            </li>
          ))}
        </ul>

        <div className="grid grid-cols-5 gap-1.5">
          {EMOTIONS.map(({ id, label }) => (
            <div key={id} className="flex flex-col gap-1.5 rounded-lg border border-line px-2.5 py-2">
              <span className="text-2xs font-semibold text-muted">{label}</span>
              <span className="text-xl leading-none font-extrabold">{call.readings[id].toFixed(2)}</span>
              <Meter value={call.readings[id]} calm={id === 'calm'} showValue={false} size="xs" />
            </div>
          ))}
        </div>

        <div className="flex items-center gap-2 pt-1">
          <Button variant="ghost" onClick={handoff.dismiss}>
            Let Ava continue
          </Button>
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
