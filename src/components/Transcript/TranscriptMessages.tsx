'use client';

import { useEffect, useRef } from 'react';
import { EmptyState } from '@/components/ui/EmptyState/EmptyState';
import { callerName, transcriptFor } from '@/lib/desk';
import type { DeskCall } from '@/types/desk';
import { TranscriptLine } from './TranscriptLine';

export function TranscriptMessages({ call }: { call: DeskCall }) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const items = transcriptFor(call);

  // Follow the conversation as lines arrive or the selected call changes.
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [call.id, items.length]);

  return (
    <div ref={scrollRef} className="flex min-h-45 flex-1 flex-col gap-3.5 overflow-auto px-4.5 py-4">
      {call.lines.length > 0 && (
        <p className="self-center text-2xs text-muted">
          Scripted transcript, for the specialist only. The borrower&apos;s state never uses the words.
        </p>
      )}
      {items.map((item, index) => (
        <TranscriptLine
          key={`${call.id}-${index}`}
          item={item}
          callerName={callerName(call)}
          agent={call.agent}
        />
      ))}
      {items.length === 0 && <EmptyState message="Waiting for the call to begin." />}
    </div>
  );
}
