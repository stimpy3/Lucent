// Layout and made-up activations for the decorative emotion network.
import { EMOTIONS } from '@/lib/emotions';
import { clampReading } from '@/lib/simulation';
import type { Readings } from '@/types';

export const VIEW = { width: 360, height: 236, top: 24, bottom: 8 };
export const LAYER_SIZES = [6, 7, 5, 5];
export const LAYER_X = [70, 145, 212, 262];

// Server and browser must render identical numbers: use integer hashing (Math.sin differs between
// JavaScript engines) and round anything derived from Math.exp.
function noise(a: number, b: number, c: number): number {
  let h = Math.imul(a + 1, 374761393) ^ Math.imul(b + 1, 668265263) ^ Math.imul(c + 1, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1103515245);
  return (((h ^ (h >>> 16)) >>> 0) / 2 ** 32) * 2 - 1;
}

const round = (value: number) => Math.round(value * 1000) / 1000;
const sigmoid = (x: number) => round(1 / (1 + Math.exp(-x)));

export const nodeY = (layer: number, index: number) =>
  round(VIEW.top + ((index + 0.5) * (VIEW.height - VIEW.top - VIEW.bottom)) / LAYER_SIZES[layer]);

function inputSignals(r: Readings) {
  return [
    { label: 'Pitch Δ', value: 0.25 + 0.6 * r.anger },
    { label: 'Volume', value: 0.2 + 0.65 * r.anger },
    { label: 'Speech rate', value: 0.25 + 0.55 * r.frustration },
    { label: 'Pauses', value: 0.15 + 0.7 * r.confusion },
    { label: 'Lexical −', value: 0.1 + 0.8 * r.frustration },
    { label: 'Interrupts', value: 0.05 + 0.85 * r.anger },
  ];
}

export function buildNetwork(readings: Readings, tick: number) {
  const inputs = inputSignals(readings).map((signal, i) => ({
    ...signal,
    // A little jitter each tick so the network looks alive.
    value: clampReading(signal.value + noise(tick, i, 0) * 0.04),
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
  activations.push(EMOTIONS.map(({ id }) => readings[id]));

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
