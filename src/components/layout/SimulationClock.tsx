'use client';

import { useEffect } from 'react';
import { LiveConnection } from './LiveConnection';
import { useDesk } from '@/store/desk-store';

const REPLAY_TICK_MS = 1000;

/** Drives the scripted calls. Mounted once, so they keep running across pages. */
export function SimulationClock() {
  const advanceDesk = useDesk((s) => s.advance);

  // Replay calls produce one record a second, as the backend does.
  useEffect(() => {
    const interval = setInterval(advanceDesk, REPLAY_TICK_MS);
    return () => clearInterval(interval);
  }, [advanceDesk]);

  return <LiveConnection />;
}
