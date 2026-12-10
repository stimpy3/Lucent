import type { Emotion, Readings } from '@/types';

export const EMOTIONS: { id: Emotion; label: string }[] = [
  { id: 'anger', label: 'Anger' },
  { id: 'frustration', label: 'Frustration' },
  { id: 'anxiety', label: 'Anxiety' },
  { id: 'confusion', label: 'Confusion' },
  { id: 'calm', label: 'Calm' },
];

/** Single number that decides whether a call needs a person. */
export function escalationIndex(r: Readings): number {
  return 0.6 * r.anger + 0.4 * r.frustration;
}

function strongest(r: Readings, ids: typeof EMOTIONS) {
  return ids.reduce((best, emotion) => (r[emotion.id] > r[best.id] ? emotion : best));
}

/** "Anger 0.88" for the strongest of all five emotions. */
export function peakEmotionLabel(r: Readings): string {
  const top = strongest(r, EMOTIONS);
  return `${top.label} ${r[top.id].toFixed(2)}`;
}

/** The strongest negative emotion, or just "Calm" when calm outweighs it. */
export function dominantEmotionLabel(r: Readings): string {
  const top = strongest(
    r,
    EMOTIONS.filter((e) => e.id !== 'calm'),
  );
  return r.calm > r[top.id] ? 'Calm' : `${top.label} ${r[top.id].toFixed(2)}`;
}
