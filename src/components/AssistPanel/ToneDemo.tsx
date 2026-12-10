'use client';

import { Button } from '@/components/ui/Button/Button';
import { useDesk } from '@/store/desk-store';
import type { DeskCall } from '@/types/desk';

/** Say one line two ways, to show the collector tone flag. */
export function ToneDemo({ call }: { call: DeskCall }) {
  const say = useDesk((s) => s.say);
  // No payment ask on a locked call or to a vulnerable borrower, even in a demo.
  const line =
    call.latched || call.noPressure
      ? 'Please listen to me for a moment.'
      : 'Your instalment is overdue. When will you pay it?';

  return (
    <div className="flex flex-wrap items-center gap-2 border-t border-line-soft px-4 py-2">
      <span className="min-w-40 flex-1 text-xs text-muted">Tone demo (scripted): “{line}”</span>
      <Button size="sm" variant="outline" onClick={() => say(call.id, line, 'respectful')}>
        Say respectfully
      </Button>
      <Button size="sm" variant="outline" onClick={() => say(call.id, line, 'pressuring')}>
        Say pressuringly
      </Button>
    </div>
  );
}
