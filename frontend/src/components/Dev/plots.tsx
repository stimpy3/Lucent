'use client';

import { type RefObject, useEffect, useRef } from 'react';
import { cn } from '@/lib/cn';

// Canvas cannot read the theme's classes; these are its accent-strong and alert colours.
const POSITIVE = '111, 130, 219';
const NEGATIVE = '224, 122, 60';

/** The last few seconds of microphone audio, redrawn every frame. */
export function Waveform({ samples }: { samples: RefObject<Float32Array> }) {
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    let frame = 0;
    const draw = () => {
      const c = canvas.current;
      const g = c?.getContext('2d');
      if (c && g) {
        const x = samples.current;
        const per = Math.floor(x.length / c.width);
        const half = c.height / 2;
        g.clearRect(0, 0, c.width, c.height);
        g.fillStyle = `rgb(${POSITIVE})`;
        for (let col = 0; col < c.width; col++) {
          let min = 0;
          let max = 0;
          for (let i = col * per; i < (col + 1) * per; i++) {
            if (x[i] < min) min = x[i];
            if (x[i] > max) max = x[i];
          }
          g.fillRect(col, half - max * half, 1, Math.max(1, (max - min) * half));
        }
      }
      frame = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [samples]);

  return (
    <canvas
      ref={canvas}
      width={1000}
      height={110}
      aria-label="Microphone waveform, last 5 seconds"
      className="h-28 w-full rounded-md bg-surface-sunken"
    />
  );
}

/** A grid of numbers as colour: blue above zero, orange below. `columns[x][y]`. */
export function Heatmap({
  columns,
  label,
  height = 64,
}: {
  columns: number[][];
  label: string;
  height?: number;
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const rows = columns[0]?.length ?? 0;
  const scale = Math.max(1e-9, ...columns.flatMap((c) => c.map(Math.abs)));

  useEffect(() => {
    const g = canvas.current?.getContext('2d');
    if (!g) return;
    g.clearRect(0, 0, columns.length, rows);
    columns.forEach((column, x) =>
      column.forEach((v, y) => {
        g.fillStyle = `rgba(${v >= 0 ? POSITIVE : NEGATIVE}, ${Math.abs(v) / scale})`;
        g.fillRect(x, y, 1, 1);
      }),
    );
  }, [columns, rows, scale]);

  return (
    <figure className="min-w-0">
      <canvas
        ref={canvas}
        width={columns.length}
        height={rows}
        aria-label={label}
        className="w-full rounded-sm bg-surface-sunken [image-rendering:pixelated]"
        style={{ height }}
      />
      <figcaption className="mt-0.5 truncate text-2xs text-muted">
        {label} · full colour = ±{scale.toFixed(2)}
      </figcaption>
    </figure>
  );
}

/** Values between 0 and 1 as labelled bars. */
export function Bars({ values }: { values: [string, number][] }) {
  return (
    <dl className="flex flex-col gap-1">
      {values.map(([name, v]) => (
        <div key={name} className="flex items-center gap-2 text-xs">
          <dt className="w-24 flex-none truncate text-muted">{name}</dt>
          <dd className="h-2.5 flex-1 overflow-hidden rounded-full bg-track">
            <span className="block h-full bg-accent-strong" style={{ width: `${Math.min(1, v) * 100}%` }} />
          </dd>
          <dd className="w-12 text-right font-mono">{v.toFixed(3)}</dd>
        </div>
      ))}
    </dl>
  );
}

/** Loudness in each 500 Hz band from low to high pitch. */
export function Spectrum({ db, label }: { db: number[]; label: string }) {
  return (
    <figure className="flex items-end gap-2">
      <figcaption className="w-20 flex-none text-2xs text-muted">{label}</figcaption>
      <div className="flex h-10 flex-1 items-end gap-0.5 rounded-sm bg-surface-sunken px-1">
        {db.map((v, i) => (
          <span
            key={i}
            title={`${i * 500}–${(i + 1) * 500} Hz: ${v} dB`}
            className="flex-1 rounded-t-sm bg-accent-strong"
            style={{ height: `${Math.max(2, Math.min(100, ((v + 60) / 80) * 100))}%` }}
          />
        ))}
      </div>
    </figure>
  );
}

/** Loudness of each tenth of a second; filled bars counted as voice. */
export function LoudnessBars({
  db,
  voiced,
  threshold,
}: {
  db: number[];
  voiced: boolean[];
  threshold: number;
}) {
  const height = (v: number) => `${Math.max(2, Math.min(100, ((v + 90) / 90) * 100))}%`;
  return (
    <div className="h-20 rounded-md bg-surface-sunken p-1">
      <div className="relative flex h-full items-end gap-0.5">
        {db.map((v, i) => (
          <span
            key={i}
            title={`${v} dBFS`}
            className={cn('flex-1 rounded-sm', voiced[i] ? 'bg-accent-strong' : 'bg-line')}
            style={{ height: height(v) }}
          />
        ))}
        <span
          className="absolute inset-x-0 border-t border-dashed border-alert"
          style={{ bottom: height(threshold) }}
        />
      </div>
    </div>
  );
}
