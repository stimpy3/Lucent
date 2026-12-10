import type { DeskCall } from '@/types/desk';

/** Above this, a second reads as distressed and counts towards the latch (2 of the last 3 lock). */
export const DISTRESS_LINE = 0.5;

/** The model's distress probability the last time someone spoke, 0 to 1. Null before that. */
export function distressNow({ records, scale = 1 }: DeskCall): number | null {
  const heard = records.findLast((r) => r.speech);
  if (!heard?.speech) return null;
  const [calm, angry, distressed] = heard.p;
  return (distressed * scale) / (calm + angry + distressed * scale);
}
