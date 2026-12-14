// What the person taking over needs at a glance, without a transcript or audio. Pure: no React, no store.
import { transcriptFor } from '@/lib/desk';
import type { DeskCall, State } from '@/types/desk';

export interface Stretch {
  from: number;
  to: number;
  state: State;
}

/** The voice state over the call, one entry per unbroken stretch. Silent seconds are left out. */
export function timeline({ records }: Pick<DeskCall, 'records'>): Stretch[] {
  const out: Stretch[] = [];
  for (const r of records) {
    if (!r.speech) continue;
    const last = out.at(-1);
    if (last?.state === r.reading.state) last.to = r.t;
    else out.push({ from: r.t, to: r.t, state: r.reading.state });
  }
  return out;
}

/** What Ava may not do, and the pressure lines the latch actually stopped on this call. */
export function blockedActions(call: DeskCall): { never: string[]; tried: { at: number; what: string }[] } {
  const never = call.latched || call.noPressure ? ['push for payment today', 'warn about consequences'] : [];
  const tried = transcriptFor(call)
    .filter((i) => i.blocked && i.requests)
    .map((i) => ({ at: i.at, what: i.requests as string }));
  return { never, tried };
}

/** A first line for the person taking over. Fixed text, chosen by why the call reached them. */
export function opener({ reason, noPressure }: Pick<DeskCall, 'reason' | 'noPressure'>): string {
  if (reason.includes('crying')) return 'Take your time, there is no hurry. I am here.';
  if (reason.includes('poor audio')) return 'Sorry, the line was unclear. Can you hear me well now?';
  if (reason.includes('on request')) return 'You asked to speak with a person. How can I help?';
  if (noPressure) return 'I am not calling to collect anything right now. How are you doing?';
  return 'Nobody will ask you for a payment right now. Would you like to tell me what has happened?';
}
