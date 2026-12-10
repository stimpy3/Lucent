// Layout and made-up activations for the illustrative network. Nothing here comes from the model's weights.
import type { ModelState } from '@/types/desk';

export const OUTPUTS: { id: ModelState; label: string }[] = [
  { id: 'calm', label: 'Calm' },
  { id: 'angry', label: 'Angry' },
  { id: 'distressed', label: 'Distress' },
];

export const VIEW = { width: 360, height: 220, top: 24, bottom: 8 };
export const LAYER_SIZES = [6, 7, 5, OUTPUTS.length];
export const LAYER_X = [88, 156, 218, 266];

// Server and browser must render identical numbers: use integer hashing (Math.sin differs between
// JavaScript engines) and round anything derived from Math.exp.
function noise(a: number, b: number, c: number): number {
  let h = Math.imul(a + 1, 374761393) ^ Math.imul(b + 1, 668265263) ^ Math.imul(c + 1, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1103515245);
  return (((h ^ (h >>> 16)) >>> 0) / 2 ** 32) * 2 - 1;
}

const round = (value: number) => Math.round(value * 1000) / 1000;
const clamp = (value: number) => Math.max(0.02, Math.min(0.98, value));
const sigmoid = (x: number) => round(1 / (1 + Math.exp(-x)));

export const nodeY = (layer: number, index: number) =>
  round(VIEW.top + ((index + 0.5) * (VIEW.height - VIEW.top - VIEW.bottom)) / LAYER_SIZES[layer]);

/** Voice measures that would go with these readings. All come from the sound, none from words. */
function inputSignals([, angry, distressed]: [number, number, number], arousal: number) {
  const energy = (arousal + 1) / 2;
  return [
    { label: 'Pitch change', value: 0.2 + 0.7 * energy },
    { label: 'Loudness', value: 0.15 + 0.7 * energy },
    { label: 'Loud. range', value: 0.2 + 0.65 * angry },
    { label: 'Speech rate', value: 0.7 - 0.5 * distressed },
    { label: 'Pauses', value: 0.15 + 0.75 * distressed },
    { label: 'Voice quality', value: 0.2 + 0.6 * distressed },
  ];
}

export function buildNetwork(p: [number, number, number], arousal: number, tick: number) {
  const inputs = inputSignals(p, arousal).map((signal, i) => ({
    ...signal,
    // A little jitter each tick so the picture looks alive.
    value: round(clamp(signal.value + noise(tick, i, 0) * 0.04)),
  }));

  const activations: number[][] = [inputs.map((input) => input.value)];
  for (let layer = 1; layer < 3; layer++) {
    const previous = activations[layer - 1];
    activations.push(
      Array.from({ length: LAYER_SIZES[layer] }, (_, j) =>
        sigmoid(previous.reduce((sum, v, i) => sum + noise(layer, i, j) * (v - 0.4) * 3, 0)),
      ),
    );
  }
  activations.push([...p]);

  const edges = LAYER_SIZES.slice(0, -1).flatMap((size, layer) =>
    Array.from({ length: size }, (_, i) =>
      Array.from({ length: LAYER_SIZES[layer + 1] }, (_, j) => ({
        key: `${layer}-${i}-${j}`,
        x1: LAYER_X[layer],
        y1: nodeY(layer, i),
        x2: LAYER_X[layer + 1],
        y2: nodeY(layer + 1, j),
        strength: round(activations[layer][i] * Math.abs(noise(layer + 5, i, j))),
      })),
    ).flat(),
  );

  return { inputs, activations, edges };
}
