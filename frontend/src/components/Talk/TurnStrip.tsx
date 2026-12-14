'use client';

import { useEffect, useState } from 'react';
import { cn } from '@/lib/cn';

export type Turn = 'off' | 'connecting' | 'listening' | 'speaking' | 'thinking' | 'locked' | 'over';

const TURNS: Record<Turn, { text: string; box: string; dot: string }> = {
  off: { text: 'Mic off', box: 'bg-surface-soft text-muted', dot: 'bg-line' },
  connecting: { text: 'Connecting', box: 'bg-surface-soft text-muted', dot: 'bg-muted' },
  listening: {
    text: 'Your turn: listening',
    box: 'bg-accent text-accent-ink-deep',
    dot: 'bg-accent-ink-deep',
  },
  speaking: {
    text: 'Ava is speaking: you are not heard',
    box: 'bg-ink text-surface',
    dot: 'bg-accent',
  },
  thinking: { text: 'Working out your words', box: 'bg-surface-sunken text-ink', dot: 'bg-alert' },
  locked: { text: 'With a person', box: 'bg-distressed-soft text-distressed-ink', dot: 'bg-distressed' },
  over: { text: 'Call over', box: 'bg-surface-soft text-muted', dot: 'bg-muted' },
};

/** Whose turn it is, and how long the call has run. */
export function TurnStrip({ turn, since }: { turn: Turn; since: number | null }) {
  const [now, setNow] = useState(0);
  const running = turn !== 'off' && turn !== 'over' && turn !== 'locked';
  useEffect(() => {
    if (!running) return;
    setNow(Date.now());
    const timer = setInterval(() => setNow(Date.now()), 500);
    return () => clearInterval(timer);
  }, [running]);

  const { text, box, dot } = TURNS[turn];
  const seconds = since === null ? null : Math.max(0, Math.floor((now - since) / 1000));
  const live = turn === 'listening' || turn === 'speaking' || turn === 'thinking';

  return (
    <div className={cn('flex items-center gap-2 rounded-full px-3.5 py-2 text-xs font-bold', box)}>
      <span aria-hidden className="relative flex size-2.5">
        {live && (
          <span
            className={cn('absolute inset-0 animate-ping rounded-full opacity-60 motion-reduce:hidden', dot)}
          />
        )}
        <span className={cn('relative size-2.5 rounded-full', dot)} />
      </span>
      <span role="status" className="mr-auto">
        {text}
      </span>
      {since !== null && seconds !== null && (
        <span className="font-mono">
          {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}
        </span>
      )}
    </div>
  );
}
