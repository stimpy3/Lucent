'use client';

import { TurnList } from '@/components/Insights/TurnList';
import { EmptyState } from '@/components/ui/EmptyState/EmptyState';
import { callerName, transcriptFor } from '@/lib/desk';
import type { DeskCall } from '@/types/desk';
import { TranscriptLine } from './TranscriptLine';

/** The live line has no transcript: one row per thing the borrower said, by how it sounded. */
export function TurnTimeline({ call }: { call: DeskCall }) {
  return (
    <div className="flex min-h-30 flex-1 flex-col gap-2 overflow-auto px-4.5 py-4">
      <p className="text-2xs text-muted">Turns heard on this call. No words are transcribed or used.</p>
      {call.turns.length > 0 ? <TurnList call={call} /> : <EmptyState message="No finished turn yet." />}
      {/* Joins, the lock and anything the specialist said. */}
      {transcriptFor(call).map((item, index) => (
        <TranscriptLine key={index} item={item} callerName={callerName(call)} agent={call.agent} />
      ))}
    </div>
  );
}
