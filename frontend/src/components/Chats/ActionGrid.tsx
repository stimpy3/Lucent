import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';
import { ACTIONS } from '@/types/desk';

const PRESSURE: readonly string[] = ['push for payment today', 'warn about consequences'];
const HAND_OFF = 'hand off to a human';

/** All six actions, always listed: the one in force, and which the latch does not allow. */
export function ActionGrid({
  allowed,
  current,
  vulnerable,
}: {
  allowed: string[];
  current?: string | null;
  vulnerable?: boolean;
}) {
  const locked = allowed.length === 1 && allowed[0] === HAND_OFF;

  return (
    <>
      <ul className="grid grid-cols-2 gap-1.5" aria-label="Actions">
        {ACTIONS.map((action) => {
          const open = allowed.includes(action);
          return (
            <li
              key={action}
              aria-current={action === current || undefined}
              className={cn(
                'flex flex-col items-start gap-1 rounded-control border px-2 py-1.5 text-xs font-semibold',
                action === current ? 'border-ink bg-ink text-surface' : 'border-transparent bg-surface-soft',
                !open && 'bg-surface-sunken text-muted line-through',
              )}
            >
              <span className="first-letter:uppercase">{action}</span>
              {PRESSURE.includes(action) && <Tag tone={open ? 'accent' : 'neutral'}>pressure</Tag>}
              {!open && <span className="sr-only">not allowed</span>}
            </li>
          );
        })}
      </ul>
      {ACTIONS.some((action) => !allowed.includes(action)) && (
        <p className="text-2xs text-muted">
          {locked
            ? 'Locked: only a person from here on.'
            : vulnerable
              ? 'Pressure never opens on this call.'
              : 'Pressure opens only after 5 calm, confident seconds in a row, and never once distress was heard.'}
        </p>
      )}
    </>
  );
}
