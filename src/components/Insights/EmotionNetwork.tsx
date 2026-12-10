import { SETTINGS } from '@/config';
import { EMOTIONS } from '@/lib/emotions';
import type { Readings } from '@/types';
import { buildNetwork, LAYER_X, nodeY, VIEW } from './network-model';

const CAPTIONS = [
  { text: 'SIGNALS', x: LAYER_X[0] + 6, anchor: 'end' },
  { text: 'HIDDEN', x: (LAYER_X[1] + LAYER_X[2]) / 2, anchor: 'middle' },
  { text: 'EMOTIONS', x: LAYER_X[3] - 6, anchor: 'start' },
] as const;

export function EmotionNetwork({ readings, tick }: { readings: Readings; tick: number }) {
  const { inputs, activations, edges } = buildNetwork(readings, tick);
  const outputLayer = activations.length - 1;

  return (
    <div className="flex flex-col gap-1.5">
      <svg viewBox={`0 0 ${VIEW.width} ${VIEW.height}`} className="block h-auto w-full font-sans">
        {CAPTIONS.map((caption) => (
          <text
            key={caption.text}
            x={caption.x}
            y={10}
            textAnchor={caption.anchor}
            fontSize={8.5}
            letterSpacing={1}
            className="fill-muted"
          >
            {caption.text}
          </text>
        ))}

        {edges.map(({ key, strength, ...points }) => (
          <g key={key}>
            <line
              {...points}
              className="stroke-accent"
              strokeOpacity={0.06 + 0.6 * strength}
              strokeWidth={0.4 + 1.4 * strength}
            />
            {strength > 0.5 && (
              <line
                {...points}
                className="animate-flow stroke-alert"
                strokeWidth={1.2}
                strokeDasharray="2 10"
                style={{ animationDuration: `${(1.6 - strength).toFixed(2)}s` }}
              />
            )}
          </g>
        ))}

        {activations.map((layer, l) =>
          layer.map((activation, i) => {
            const output = l === outputLayer;
            const radius = output ? 7 : 5.5;
            const hot = output && activation >= SETTINGS.handoffThreshold;
            return (
              <g key={`${l}-${i}`}>
                <circle
                  cx={LAYER_X[l]}
                  cy={nodeY(l, i)}
                  r={radius}
                  className="fill-surface stroke-accent-text"
                />
                <circle
                  cx={LAYER_X[l]}
                  cy={nodeY(l, i)}
                  r={radius - 1.5}
                  className={hot ? 'fill-alert' : 'fill-accent'}
                  fillOpacity={Math.min(1, 0.1 + activation)}
                />
              </g>
            );
          }),
        )}

        {inputs.map((input, i) => (
          <text
            key={input.label}
            x={LAYER_X[0] - 12}
            y={nodeY(0, i) + 3.5}
            textAnchor="end"
            fontSize={10.5}
            className="fill-muted"
          >
            {input.label}
          </text>
        ))}
        {EMOTIONS.map(({ id, label }, i) => (
          <text
            key={id}
            x={LAYER_X[3] + 13}
            y={nodeY(outputLayer, i) + 4}
            fontSize={11.5}
            className="fill-ink"
          >
            {label} <tspan fontWeight={600}>{Math.round(readings[id] * 100)}</tspan>
          </text>
        ))}
      </svg>
      <p className="text-2xs text-muted">
        Voice + text signals → 2 hidden layers → 5 emotion heads. Line weight is live activation.
      </p>
    </div>
  );
}
