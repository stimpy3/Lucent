'use client';

import { useEffect } from 'react';
import { TICK_MS } from '@/lib/simulation';
import { useCallCenter } from '@/store/call-center-store';

/** Drives the fake live calls. Mounted once, so they keep running across pages. */
export function SimulationClock() {
  const advance = useCallCenter((s) => s.advance);

  useEffect(() => {
    const interval = setInterval(advance, TICK_MS);
    return () => clearInterval(interval);
  }, [advance]);

  return null;
}
