'use client';

import { useEffect } from 'react';
import { LiveConnection } from './LiveConnection';
import { TICK_MS } from '@/lib/simulation';
import { useCallCenter } from '@/store/call-center-store';
import { useDesk } from '@/store/desk-store';

const REPLAY_TICK_MS = 1000;

/** Drives the fake live calls. Mounted once, so they keep running across pages. */
export function SimulationClock() {
  const advance = useCallCenter((s) => s.advance);
  const advanceDesk = useDesk((s) => s.advance);

  useEffect(() => {
    const interval = setInterval(advance, TICK_MS);
    return () => clearInterval(interval);
  }, [advance]);

  // Replay calls produce one record a second, as the backend does.
  useEffect(() => {
    const interval = setInterval(advanceDesk, REPLAY_TICK_MS);
    return () => clearInterval(interval);
  }, [advanceDesk]);

  return <LiveConnection />;
}
