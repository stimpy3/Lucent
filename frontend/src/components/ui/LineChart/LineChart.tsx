'use client';

import { useState } from 'react';

const WIDTH = 300;
const PAD = 3;

interface LineChartProps {
  label: string;
  /** In time order. A null value leaves a gap. */
  points: { t: number; value: number | null }[];
  min: number;
  max: number;
  /** The first and last second shown. */
  from?: number;
  seconds: number;
  /** Shade from this second on. */
  shadeFrom?: number | null;
  height?: number;
  format?: (value: number) => string;
  /** The line's colour; the accent when not given. */
  colour?: string;
}

/** One measure over the seconds of a call. Hover to read a second. */
export function LineChart({
  label,
  points,
  min,
  max,
  from = 1,
  seconds,
  shadeFrom,
  height = 44,
  format = (v) => v.toFixed(2),
  colour = 'var(--color-accent-strong)',
}: LineChartProps) {
  const [hovered, setHovered] = useState<number | null>(null);

  const x = (t: number) => PAD + ((t - from) / Math.max(seconds - from, 1)) * (WIDTH - 2 * PAD);
  const y = (v: number) => PAD + ((max - v) / (max - min)) * (height - 2 * PAD);

  // "h0" gives a lone reading between two silences a visible dot.
  let path = '';
  let drawing = false;
  for (const { t, value } of points) {
    if (value !== null) path += `${drawing ? 'L' : 'M'}${x(t).toFixed(1)} ${y(value).toFixed(1)}h0`;
    drawing = value !== null;
  }

  const read =
    hovered === null ? points.findLast((p) => p.value !== null) : points.find((p) => p.t === hovered);

  return (
    <figure>
      <figcaption className="flex justify-between text-2xs text-muted">
        <span className="font-semibold">{label}</span>
        <span className="font-mono">
          {hovered !== null && `${hovered}s · `}
          {read?.value == null ? '–' : format(read.value)}
        </span>
      </figcaption>
      <svg
        viewBox={`0 0 ${WIDTH} ${height}`}
        className="w-full rounded-md bg-surface-soft"
        role="img"
        aria-label={`${label} over the call`}
        onPointerMove={(event) => {
          const box = event.currentTarget.getBoundingClientRect();
          const share = (event.clientX - box.left) / box.width;
          setHovered(Math.min(seconds, Math.max(from, Math.round(share * (seconds - from)) + from)));
        }}
        onPointerLeave={() => setHovered(null)}
      >
        {shadeFrom != null && (
          <rect
            x={x(Math.max(shadeFrom, from))}
            y={0}
            width={Math.max(WIDTH - x(Math.max(shadeFrom, from)), 0)}
            height={height}
            className="fill-alert-soft"
          />
        )}
        {min < 0 && <line x1={0} x2={WIDTH} y1={y(0)} y2={y(0)} className="stroke-line" />}
        {hovered !== null && (
          <line x1={x(hovered)} x2={x(hovered)} y1={0} y2={height} className="stroke-muted" />
        )}
        <path d={path} fill="none" strokeWidth={2} strokeLinecap="round" stroke={colour} />
      </svg>
    </figure>
  );
}
