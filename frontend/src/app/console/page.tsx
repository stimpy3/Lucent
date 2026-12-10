import { CallList } from '@/components/CallList/CallList';
import { InsightsPanel } from '@/components/Insights/InsightsPanel';
import { TranscriptPanel } from '@/components/Transcript/TranscriptPanel';

export default function ConsolePage() {
  return (
    <div className="grid h-full grid-cols-[18.75rem_minmax(0,1fr)_23.75rem] grid-rows-[minmax(0,1fr)] gap-3">
      <CallList />
      <TranscriptPanel />
      <InsightsPanel />
    </div>
  );
}
