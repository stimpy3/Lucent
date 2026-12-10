'use client';

import { CustomerCards } from './CustomerCards';
import { EmotionCard } from './EmotionCard';
import { useSelectedCall } from '@/store/use-selected-call';

export function InsightsPanel() {
  const call = useSelectedCall();

  return (
    <aside className="flex min-h-0 flex-col gap-3 overflow-auto">
      <EmotionCard call={call} />
      <CustomerCards customerId={call.customerId} />
    </aside>
  );
}
