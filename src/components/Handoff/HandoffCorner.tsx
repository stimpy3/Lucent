import { Button } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { firstName } from '@/lib/format';
import type { Handoff } from './use-handoff';

/** Less intrusive alternative to the modal (SETTINGS.handoffStyle = 'corner'). */
export function HandoffCorner({ handoff }: { handoff: Handoff }) {
  const { call, customer, reasons } = handoff;

  return (
    <div className="fixed right-5 bottom-5 z-50 w-97.5 overflow-hidden rounded-xl border-2 border-ink bg-surface shadow-float">
      <header className="flex items-center gap-2.5 bg-alert px-3.5 py-2.5">
        <span className="grid size-7 place-items-center rounded-full bg-ink text-surface">
          <Icon name="alert" size={14} />
        </span>
        <h2 className="flex-1 text-sm font-extrabold">Handoff · {customer.name}</h2>
        <span className="font-mono text-xs">{handoff.waiting}</span>
      </header>

      <div className="flex flex-col gap-2.5 p-3.5">
        <div className="flex items-baseline gap-2.5">
          <span className="text-figure leading-none font-extrabold tracking-tighter">
            {call.escalation.toFixed(2)}
          </span>
          <span className="text-xs text-muted">escalation · {call.topic}</span>
        </div>
        <p className="rounded-md bg-surface-soft px-2.5 py-2 text-body leading-snug">{reasons[0]}</p>
        <div className="flex gap-1.5">
          <Button variant="ghost" size="sm" onClick={handoff.dismiss}>
            Dismiss
          </Button>
          <span className="flex-1" />
          <Button variant="secondary" size="sm" onClick={handoff.sendToBackup}>
            Send to {firstName(handoff.backupName)}
          </Button>
          <Button size="sm" onClick={handoff.take}>
            Take call
          </Button>
        </div>
      </div>
    </div>
  );
}
