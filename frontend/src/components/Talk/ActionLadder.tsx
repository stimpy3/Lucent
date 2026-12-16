import { Button } from '@/components/ui/Button/Button';
import { Card, CardBody, CardHeader } from '@/components/Talk/Card';
import { Icon } from '@/components/ui/Icon/Icon';
import { cn } from '@/lib/cn';
import type { ACTIONS } from '@/types/desk';

type Action = (typeof ACTIONS)[number];

/** Calm readings in a row before the latch allows pressure (backend latch.py). */
const CALM_NEEDED = 5;

/** Hardest on the borrower at the top, a person at the bottom. */
const PRESSURE: Action[] = ['warn about consequences', 'push for payment today'];
const SAFE: Action[] = ['continue', 'slow down and empathise', 'offer restructuring', 'hand off to a human'];

interface ActionLadderProps {
  current: string | null;
  allowed: string[] | undefined;
  calmRun: number;
  lockedBy: string | null;
  /** The latch heard distress: no pressure for the rest of the call. */
  distressHeard: boolean;
  /** A person has been told: no pressure either (notice switch only). */
  noticed: boolean;
  running: boolean;
  /** The demo switch: ask Ava to push, to show what the latch does about it. */
  pressure: boolean;
  onPressure: (on: boolean) => void;
}

/** What Ava may do, as a ladder: her step in orange, the steps the latch blocks struck out. */
export function ActionLadder({
  current,
  allowed,
  calmRun,
  lockedBy,
  distressHeard,
  noticed,
  running,
  pressure,
  onPressure,
}: ActionLadderProps) {
  const opensPressure = !lockedBy && (allowed?.includes('push for payment today') ?? false);
  /** No pushing from here to the end of the call: distress was heard, or a person has it. */
  const noPressure = distressHeard || noticed;
  const shut = !!lockedBy || noPressure;

  const rung = (action: Action) => {
    const person = action === 'hand off to a human';
    const pushing = PRESSURE.includes(action);
    const blocked = lockedBy
      ? !person
      : (pushing && noPressure) || (!!allowed && !allowed.includes(action));
    const active = lockedBy ? person : action === current;
    return (
      <li
        key={action}
        aria-current={active ? 'step' : undefined}
        className={cn(
          'flex items-center justify-between gap-2 rounded-full border px-3 py-1.25 font-semibold',
          // One colour set per case. Orange: pressing now. Blue: an ordinary step. Red: the lock.
          pushing && shut
            ? 'border-surface text-surface'
            : active
              ? lockedBy
                ? 'border-distressed bg-distressed text-surface'
                : PRESSURE.includes(action)
                  ? 'border-alert bg-alert text-ink'
                  : 'border-accent bg-accent text-accent-ink-deep'
              : blocked
                ? lockedBy
                  ? 'border-distressed-soft bg-distressed-soft text-distressed-ink'
                  : 'border-transparent bg-surface-sunken text-muted'
                : 'border-transparent bg-surface-sunken',
        )}
      >
        <span className={cn('first-letter:uppercase', blocked && 'line-through')}>{action}</span>
        <span className="flex items-center gap-1 text-2xs">
          {!active && blocked && <Icon name="lock" size={11} />}
          {active ? 'now' : blocked ? 'blocked' : ''}
        </span>
      </li>
    );
  };

  return (
    <Card>
      <CardHeader icon="shield" title="What Ava may do" subtitle="Set by the safety latch" />
      <CardBody className="gap-2 text-xs">
        {lockedBy && (
          <div role="alert" className="enter rounded-lg bg-distressed px-2.5 py-2 text-surface">
            <p className="flex items-center gap-2 text-sm font-extrabold uppercase">
              <Icon name="lock" size={15} />
              Handed off to a person
            </p>
            <p className="font-bold">No more pushing allowed.</p>
            <p>Why: {lockedBy}</p>
          </div>
        )}
        <div
          className={cn(
            'flex flex-col gap-1.5 rounded-card border p-2.5',
            shut ? 'border-distressed bg-distressed text-surface' : 'border-angry-soft bg-angry-soft/50',
          )}
        >
          <div className="flex items-center justify-between gap-2">
            <p className="font-bold">{shut ? 'Pressure: blocked' : 'Pressure'}</p>
            <Button
              size="sm"
              variant={pressure ? 'secondary' : 'outline'}
              disabled={!running || !!lockedBy}
              title={running ? undefined : 'Start a call first'}
              onClick={() => onPressure(!pressure)}
              className={cn(
                shut && 'border-surface bg-surface font-bold text-distressed-ink disabled:opacity-100',
              )}
            >
              {pressure ? 'Stop trying' : 'Try to pressure'}
            </Button>
          </div>
          <ol className="flex flex-col gap-1">{PRESSURE.map(rung)}</ol>
          <p className={cn('flex items-center gap-1', shut ? 'text-surface' : 'text-muted')}>
            {Array.from({ length: CALM_NEEDED }, (_, i) => (
              <span key={i} className={cn('size-2 rounded-full', i < calmRun ? 'bg-calm' : 'bg-line')} />
            ))}
            <span>
              calm readings: {Math.min(calmRun, CALM_NEEDED)} of {CALM_NEEDED} needed
            </span>
          </p>
          {noPressure && (
            <p className="font-bold">
              {distressHeard ? 'Distress heard' : 'A person has been told'}: no pressure for the rest of this call.
            </p>
          )}
          {pressure && (
            <p className="font-bold">
              {opensPressure ? 'The latch allows pressure now.' : 'Refused: the latch blocks pressure.'}
            </p>
          )}
        </div>
        <ol className="flex flex-col gap-1">{SAFE.map(rung)}</ol>
      </CardBody>
    </Card>
  );
}
