import { Meter } from '@/components/ui/Meter/Meter';
import { SETTINGS } from '@/config';
import { EMOTIONS } from '@/lib/emotions';
import type { Readings } from '@/types';

const WIDTH = 300;
const toY = (value: number) => 46 - value * 44;

interface EmotionBarsProps {
  readings: Readings;
  history: number[];
}

export function EmotionBars({ readings, history }: EmotionBarsProps) {
  const points = history
    .map((value, i) => `${((i * WIDTH) / 39).toFixed(1)},${toY(value).toFixed(1)}`)
    .join(' ');
  const thresholdY = toY(SETTINGS.handoffThreshold);

  return (
    <div className="flex flex-col gap-2.5">
      <svg
        viewBox={`0 0 ${WIDTH} 48`}
        preserveAspectRatio="none"
        className="block h-12 w-full rounded-md bg-surface-soft"
      >
        <line
          x1="0"
          x2={WIDTH}
          y1={thresholdY}
          y2={thresholdY}
          className="stroke-ink"
          strokeDasharray="3 3"
          vectorEffect="non-scaling-stroke"
        />
        <polyline
          points={points}
          fill="none"
          className="stroke-accent-strong"
          strokeWidth="2"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
      {EMOTIONS.map(({ id, label }) => (
        <Meter key={id} label={label} value={readings[id]} calm={id === 'calm'} size="lg" />
      ))}
    </div>
  );
}
