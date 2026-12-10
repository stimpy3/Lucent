'use client';

import { Button } from '@/components/ui/Button/Button';
import { useCallCenter } from '@/store/call-center-store';

export function WrapUpBar({ callId }: { callId: string }) {
  const handBackToAi = useCallCenter((s) => s.handBackToAi);
  const openFollowUp = useCallCenter((s) => s.openFollowUp);
  const resolveCall = useCallCenter((s) => s.resolveCall);

  return (
    <div className="flex items-center gap-2 border-t border-line-soft bg-surface px-4 py-2.5">
      <span className="flex-1 text-xs font-bold text-muted">Wrap-up</span>
      <Button variant="ghost" onClick={() => handBackToAi(callId)}>
        Hand back to Ava
      </Button>
      <Button variant="secondary" onClick={() => openFollowUp(callId)}>
        Leave open · follow up
      </Button>
      <Button onClick={() => resolveCall(callId)}>Resolve &amp; end call</Button>
    </div>
  );
}
