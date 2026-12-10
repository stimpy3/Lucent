import type { ReactNode } from 'react';
import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';
import { STAGES, type StageId } from './stage-info';

/** The "i" beside a stage: its description on hover or keyboard focus. */
function InfoTip({ id }: { id: StageId }) {
  return (
    <span className="group relative inline-flex">
      <button
        type="button"
        aria-label={`About: ${STAGES[id].title}`}
        aria-describedby={`info-${id}`}
        className="grid size-4.5 place-items-center rounded-full border border-line font-mono text-2xs text-muted"
      >
        i
      </button>
      <span
        role="tooltip"
        id={`info-${id}`}
        className="invisible absolute top-6 left-0 z-20 w-72 rounded-lg bg-ink px-3 py-2 text-xs font-medium text-surface shadow-float group-focus-within:visible group-hover:visible"
      >
        {STAGES[id].info}
      </span>
    </span>
  );
}

interface StageProps {
  id: StageId;
  step: number;
  /** Not in the live pipeline yet. */
  missing?: boolean;
  note?: ReactNode;
  className?: string;
  children?: ReactNode;
}

export function Stage({ id, step, missing, note, className, children }: StageProps) {
  return (
    <section
      className={cn(
        'flex min-w-0 flex-col gap-2 rounded-card border border-line bg-surface p-3',
        missing && 'border-dashed bg-surface-soft',
        className,
      )}
    >
      <header className="flex items-center gap-2">
        <span className="font-mono text-2xs text-muted">{step}</span>
        <h2 className="text-sm font-bold">{STAGES[id].title}</h2>
        <InfoTip id={id} />
        {missing && <Tag tone="alert">not built</Tag>}
        <span className="ml-auto font-mono text-2xs text-muted">{note}</span>
      </header>
      {children}
    </section>
  );
}
