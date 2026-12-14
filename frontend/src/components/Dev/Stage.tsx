import type { ReactNode } from 'react';
import { cn } from '@/lib/cn';
import { STAGES, type StageId } from './stage-info';

/** The "i" beside a stage opens its description over the page, so nothing around it moves or clips it. */
function InfoTip({ id }: { id: StageId }) {
  return (
    <>
      <button
        type="button"
        aria-label={`About: ${STAGES[id].title}`}
        popoverTarget={`info-${id}`}
        className="grid size-4.5 flex-none place-items-center rounded-full bg-surface-sunken font-mono text-2xs text-muted hover:bg-ink hover:text-surface"
      >
        i
      </button>
      <div
        popover="auto"
        id={`info-${id}`}
        className="m-auto w-80 rounded-card bg-ink p-4 text-xs leading-relaxed text-surface shadow-float backdrop:bg-ink/30"
      >
        <p className="mb-1 text-sm font-bold">{STAGES[id].title}</p>
        {STAGES[id].info}
      </div>
    </>
  );
}

interface StageProps {
  id: StageId;
  step: number;
  note?: ReactNode;
  /** The body's fixed height: it is the same empty and full, so nothing moves while recording. */
  height: string;
  /** What is shown is from an earlier second. */
  held?: boolean;
  children?: ReactNode;
}

export function Stage({ id, step, note, height, held, children }: StageProps) {
  return (
    <section className="flex min-w-0 flex-none flex-col gap-2 rounded-card bg-surface p-3">
      <header className="flex h-5 items-center gap-2">
        <span className="font-mono text-2xs text-muted">{step}</span>
        <h3 className="truncate text-sm font-bold">{STAGES[id].title}</h3>
        <InfoTip id={id} />
        <span className="ml-auto min-w-0 truncate font-mono text-2xs text-muted">{note}</span>
      </header>
      <div
        className={cn(
          'flex flex-col gap-1.5 overflow-x-hidden overflow-y-auto',
          height,
          held && 'opacity-60',
        )}
      >
        {children}
      </div>
    </section>
  );
}
