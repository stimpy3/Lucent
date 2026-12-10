'use client';

import { useEffect, useRef } from 'react';
import { CUSTOMERS } from '@/data/customers';
import type { Call } from '@/types';
import { TranscriptLine } from './TranscriptLine';

export function TranscriptMessages({ call }: { call: Call }) {
  const scrollRef = useRef<HTMLDivElement>(null);

  // Follow the conversation as lines arrive or the selected call changes.
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [call.id, call.shownLines]);

  return (
    <div ref={scrollRef} className="flex min-h-45 flex-1 flex-col gap-3.5 overflow-auto px-4.5 py-4">
      {call.script.slice(0, call.shownLines).map((scriptLine, index) => (
        <TranscriptLine
          key={`${call.id}-${index}`}
          line={scriptLine}
          index={index}
          customerName={CUSTOMERS[call.customerId].name}
        />
      ))}
    </div>
  );
}
