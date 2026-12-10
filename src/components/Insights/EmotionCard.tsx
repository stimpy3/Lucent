'use client';

import { useState } from 'react';
import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { SegmentedControl } from '@/components/ui/SegmentedControl/SegmentedControl';
import { SETTINGS } from '@/config';
import { cn } from '@/lib/cn';
import { useCallCenter } from '@/store/call-center-store';
import type { Call } from '@/types';
import { EmotionBars } from './EmotionBars';
import { EmotionNetwork } from './EmotionNetwork';

type View = typeof SETTINGS.emotionView;

const VIEWS: { id: View; label: string }[] = [
  { id: 'bars', label: 'Bars' },
  { id: 'network', label: 'Network' },
];

/** Compares now with a few ticks ago. */
function trend(history: number[], current: number) {
  const change = current - (history.at(-6) ?? current);
  if (change > 0.03) return 'rising';
  if (change < -0.03) return 'falling';
  return 'steady';
}

export function EmotionCard({ call }: { call: Call }) {
  const [view, setView] = useState<View>(SETTINGS.emotionView);
  const tick = useCallCenter((s) => s.tick);
  const over = call.escalation >= SETTINGS.handoffThreshold;

  return (
    <Card>
      <CardHeader icon="activity" title="Emotion readings" subtitle="Live · updates every 1.4s" />
      <CardBody>
        <SegmentedControl options={VIEWS} value={view} onChange={setView} stretch />

        <div
          className={cn(
            'flex items-center gap-3 rounded-lg px-3 py-2.5',
            over ? 'bg-alert' : 'bg-accent-soft',
          )}
        >
          <span className="text-figure-lg leading-none font-extrabold tracking-tighter tabular-nums">
            {call.escalation.toFixed(2)}
          </span>
          <div className="flex-1 leading-snug">
            <div className="text-body font-bold">Escalation index</div>
            <div className={cn('text-xs', over ? 'text-alert-ink' : 'text-accent-text')}>
              Handoff at {SETTINGS.handoffThreshold.toFixed(2)} ·{' '}
              {trend(call.escalationHistory, call.escalation)}
            </div>
          </div>
        </div>

        {view === 'bars' ? (
          <EmotionBars readings={call.readings} history={call.escalationHistory} />
        ) : (
          <EmotionNetwork readings={call.readings} tick={tick} />
        )}
      </CardBody>
    </Card>
  );
}
