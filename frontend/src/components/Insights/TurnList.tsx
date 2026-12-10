import { StateTag } from '@/components/ui/StateTag/StateTag';
import { clock } from '@/lib/desk';
import type { DeskCall } from '@/types/desk';

export function TurnList({ call }: { call: DeskCall }) {
  return (
    <ol className="flex flex-col gap-1.5">
      {call.turns.map((turn) => (
        <li key={turn.start} className="flex items-center gap-2 text-xs">
          <span className="w-20 font-mono text-muted">
            {clock(turn.start)}–{clock(turn.end)}
          </span>
          <StateTag state={turn.state} confidence={turn.confidence} />
        </li>
      ))}
    </ol>
  );
}
